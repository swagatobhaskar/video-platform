import { SvelteMap } from "svelte/reactivity";
import type { FolderEntry } from "$lib/helpers/transcodedFolderSelection";

type UploadFileStatus =
    | "pending"
    | "presigning"
    | "uploading"
    | "uploaded"
    | "failed"
    | "cancelled";

export type UploadFile = {
    id: string;
    file: File;
    relativePath: string;
    objectKey: string | null;
    uploadUrl: string | null;
    size_bytes: number;
    uploadedBytes: number;
    status: UploadFileStatus;
    attempts: number;
    error: string | null;
    recorded: boolean;   // initialise to false in initializeFiles()
};

type PresignRequestFile = {
    file_id: string;
    relative_path: string;
    size_bytes: number;
    content_type: string;
};

type PresignResponseFile = {
    file_id: string;
    object_key: string;
    // Omitted by the backend when already_uploaded is true.
    upload_url?: string;
    already_uploaded: boolean;
};

type UploadOptions = {
    videoId: string;
    transcodedUploadSessionId: string;
    /** Parent folder name (e.g. "my-video"), shown in the UI / used as the default title. */
    folderName?: string;
    batchSize?: number;
    concurrency?: number;
    maxRetries?: number;
};

const DEFAULT_BATCH_SIZE = 50;
const DEFAULT_CONCURRENCY = 6;
const DEFAULT_MAX_RETRIES = 4;

const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

const EXTENSION_CONTENT_TYPES: Record<string, string> = {
    m4s: "video/iso.segment",
    mp4: "video/mp4",
    m3u8: "application/vnd.apple.mpegurl",
    mpd: "application/dash+xml",
};

function getContentType(file: File): string {
    if (file.type) return file.type;
    const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
    return EXTENSION_CONTENT_TYPES[ext] ?? "application/octet-stream";
}

function getBackoffDelay(attempt: number): number {
    const base = 1000;
    const max = 15_000;
    const exponential = base * 2 ** attempt;
    const jitter = Math.random() * 500; // spreads out simultaneous retries
    return Math.min(exponential + jitter, max);
}

function apiUrl(videoId: string, path: string): string {
    return `/api/video/transcoded-upload/${videoId}/${path}`;
}

async function postJson<T>(url: string, body: unknown, signal?: AbortSignal): Promise<T> {
    const response = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal,
    });

    if (!response.ok) {
        // throw new Error(`Request to ${url} failed (${response.status})`);
        let detail = "";
        try { detail = (await response.json()).message ?? ""; } catch {}
        throw new Error(`Request to ${url} failed (${response.status})${detail ? `: ${detail}` : ""}`);
    }

    return response.status === 204 ? (undefined as T) : response.json();
}

/** For the pause/resume/abort endpoints, which take transcoded_upload_session_id as a query param, not a JSON body. */
async function postWithQuery<T>(url: string, query: Record<string, string>): Promise<T> {
    const response = await fetch(`${url}?${new URLSearchParams(query)}`, { method: "POST" });

    if (!response.ok) {
        throw new Error(`Request to ${url} failed (${response.status})`);
    }

    return response.status === 204 ? (undefined as T) : response.json();
}

/** PUTs one file to its presigned R2 URL, reporting live progress via `file.uploadedBytes`. */
function putFileToR2(file: UploadFile, signal: AbortSignal): Promise<void> {
    return new Promise((resolve, reject) => {
        if (signal.aborted) return reject(new DOMException("Upload Aborted", "AbortError"));

        const xhr = new XMLHttpRequest();
        xhr.open("PUT", file.uploadUrl!);
        xhr.setRequestHeader("Content-Type", getContentType(file.file));

        xhr.upload.onprogress = event => {
            if (event.lengthComputable) file.uploadedBytes = event.loaded;
        };

        xhr.onload = () => {
            if (xhr.status >= 200 && xhr.status < 300) {
                file.uploadedBytes = file.size_bytes;
                resolve();
            } else {
                reject(new Error(`R2 upload failed with HTTP ${xhr.status}`));
            }
        };

        xhr.onerror = () => reject(new Error("Network error while uploading file."));
        xhr.onabort = () => reject(new DOMException("Upload aborted", "AbortError"));

        signal.addEventListener("abort", () => xhr.abort(), { once: true });
        xhr.send(file.file);
    });
}

export function createTranscodedFolderUploader() {
    const state = $state({
        status: "idle" as
            | "idle"
            | "uploading"
            | "paused"
            | "completed"
            | "failed"
            | "cancelled",

        files: [] as UploadFile[],
        videoId: null as string | null,
        transcodedUploadSessionId: null as string | null,
        folderName: null as string | null,
        totalBytes: 0,
        error: null as string | null,

        // Bytes/sec over a trailing window, and estimated seconds remaining.
        // null speed/eta means "not enough data yet" (just started, or paused).
        speedBytesPerSec: 0,
        etaSeconds: null as number | null,
    });

    // Replace `abortController` and `stopping` with a per-run object:
    type UploadRun = { controller: AbortController; stopped: boolean };

    let currentRun: UploadRun | null = null;
    let loopPromise: Promise<void> = Promise.resolve();
    let pauseRequest: Promise<unknown> = Promise.resolve();
    let completing = false;
    let resuming = false;

    const isDone = (f: UploadFile) => f.status === "uploaded" && f.recorded;

    // let abortController: AbortController | null = null;
    let batchSize = DEFAULT_BATCH_SIZE;
    let concurrency = DEFAULT_CONCURRENCY;
    let maxRetries = DEFAULT_MAX_RETRIES;
    // let stopping = false;

    // Rolling window of {time, bytes} samples, used to smooth the speed reading
    // instead of just diffing two consecutive ticks (which is noisy per-second).
    const SPEED_WINDOW_MS = 5000;
    let speedSamples: { time: number; bytes: number }[] = [];
    let speedInterval: ReturnType<typeof setInterval> | null = null;

    function startSpeedTracking() {
        speedSamples = [{time:  Date.now(), bytes: uploadedBytes}];
        state.speedBytesPerSec = 0;
        state.etaSeconds = null;

        speedInterval = setInterval(() => {
            const now = Date.now();
            speedSamples.push({ time: now, bytes: uploadedBytes });
            while (speedSamples.length > 2 && now - speedSamples[0].time > SPEED_WINDOW_MS) {
                speedSamples.shift();
            }
 
            const oldest = speedSamples[0];
            const elapsedSec = (now - oldest.time) / 1000;
            const bytesDelta = uploadedBytes - oldest.bytes;
 
            state.speedBytesPerSec = elapsedSec > 0 ? bytesDelta / elapsedSec : 0;
 
            const remainingBytes = state.totalBytes - uploadedBytes;
            state.etaSeconds =
                state.speedBytesPerSec > 0 ? remainingBytes / state.speedBytesPerSec : null;
        }, 1000);
    }

    function stopSpeedTracking() {
        if (speedInterval) clearInterval(speedInterval);
        speedInterval = null;
        state.speedBytesPerSec = 0;
        state.etaSeconds = null;
    }

    function initializeFiles(entries: FolderEntry[]) {
        const files = entries.map(entry => entry.file);
        state.files = entries.map(({ file, relativePath }) => ({
            id: crypto.randomUUID(),
            file,
            // relativePath: file.webkitRelativePath || file.name,
            // Explicit path from the selection helper -- file.webkitRelativePath is
            // empty for drag-and-dropped files, so it can't be relied on here.
            relativePath,
            objectKey: null,
            uploadUrl: null,
            size_bytes: file.size,
            uploadedBytes: 0,
            status: "pending",
            attempts: 0,
            error: null,
            recorded: false,  // later addition
        }));

        state.totalBytes = files.reduce((total, file) => total + file.size, 0);
        state.error = null;
        state.status = "idle";
    }

    async function requestUploadUrls(
        videoId: string,
        transcodedUploadSessionId: string,
        files: UploadFile[],
        signal: AbortSignal,
    ): Promise<void> {
        if (files.length === 0) return;

        for (const file of files) file.status = "presigning";

        const requestFiles: PresignRequestFile[] = files.map(file => ({
            file_id: file.id,
            relative_path: file.relativePath,
            size_bytes: file.size_bytes,
            content_type: getContentType(file.file),
        }));

        const { files: presigned } = await postJson<{ files: PresignResponseFile[] }>(
            apiUrl(videoId, "presign-batch"),
            { transcoded_upload_session_id: transcodedUploadSessionId, files: requestFiles },
            signal,
        );

        const byId = new SvelteMap(presigned.map(file => [file.file_id, file]));

        for (const file of files) {
            const match = byId.get(file.id);
            if (!match) {
                throw new Error(`Backend did not return an upload URL for ${file.relativePath}`);
            }

            file.objectKey = match.object_key;

            // The backend already has this file recorded as UPLOADED (e.g. after
            // a resume) -- nothing to PUT, no upload_url is even sent for it.
            if (match.already_uploaded) {
                file.status = "uploaded";
                file.recorded = true;
                file.uploadedBytes = file.size_bytes;
                continue;
            }

            if (!match.upload_url) {
                throw new Error(`Backend did not return an upload URL for ${file.relativePath}`);
            }

            file.uploadUrl = match.upload_url;
        }
    }

    async function uploadSingleFile(file: UploadFile, run: UploadRun): Promise<boolean> {
        if (!file.uploadUrl) throw new Error(`No upload URL for ${file.relativePath}`);

        while (file.attempts <= maxRetries) {
            // if (stopping) return;
            if (run.stopped) return false;

            file.status = "uploading";
            file.error = null;
            file.uploadedBytes = 0;

            try {
                await putFileToR2(file, run.controller.signal);
                file.status = "uploaded";
                return true;
            } catch (error) {
                // Pause/cancel isn't a real upload failure.
                if (error instanceof DOMException && error.name === "AbortError") {
                    file.status = "pending";    // so resume re-presigns it
                    file.uploadedBytes = 0;
                    return false;
                }

                file.attempts++;
                file.error = error instanceof Error ? error.message : "Upload failed";

                if (file.attempts > maxRetries) {
                    file.status = "failed";
                    throw error;
                }

                await sleep(getBackoffDelay(file.attempts - 1));
            }
        }
        return false;
    }

    async function recordUploadFile(
        videoId: string,
        transcodedUploadSessionId: string,
        file: UploadFile,
    ): Promise<void> {
        await postJson(
            apiUrl(videoId, "record-uploaded-file"),
            {
                transcoded_upload_session_id: transcodedUploadSessionId,
                file_id: file.id,
                relative_path: file.relativePath,
                object_key: file.objectKey,
                size: file.size_bytes,
            },
            // abortController?.signal,
            // later addition: don't abort the record-uploaded-file request if the user pauses/cancels,
            // because that would leave the file unrecorded and the upload session in a bad state.
            // no abort signal, so a pause can't cancel it
        );
    }

    async function recordWithRetry(videoId: string, transcodedUploadSessionId: string, file: UploadFile): Promise<void> {
        for (let attempt = 0; ; attempt ++) {
            try {
                await recordUploadFile(videoId, transcodedUploadSessionId, file);
                return;
            } catch (error) {
                if (attempt >= maxRetries) throw error;
                await sleep(getBackoffDelay(attempt))
            }
        }
    }

    async function uploadWithWorkerPool(
        videoId: string,
        transcodedUploadSessionId: string,
        files: UploadFile[],
        run: UploadRun,
    ): Promise<void> {
        let nextIndex = 0;

        async function worker() {
            // while (true) {
                // if (stopping) return;
            while (!run.stopped) {
                
                const index = nextIndex++;
                if (index >= files.length) return;

                const file = files[index];
                if (file.status === "uploaded" && file.recorded) continue;

                try {
                    // Uploaded earlier but never recorded (e.g. paused mid-record): skip the PUT.
                    if (file.status !== "uploaded") {
                       const uploaded = await uploadSingleFile(file, run);
                       if (!uploaded) continue;      // paused / cancelled
                    }

                    await recordWithRetry(videoId, transcodedUploadSessionId, file);
                    file.recorded = true;
                } catch (error) {
                    if (run.stopped) return;
                    console.error("File upload failed:", file.relativePath, error);
                }
            }
        }

        const workers = Array.from({ length: Math.min(concurrency, files.length) }, worker);
        await Promise.all(workers);
    }

    async function complete(videoId: string, transcodedUploadSessionId: string): Promise<void> {
        const files = state.files
            // .filter(file => file.status === "uploaded")
            .filter(isDone)
            .map(file => ({
                file_id: file.id,
                relative_path: file.relativePath,
                object_key: file.objectKey,
                size: file.size_bytes,
            }));

        await postJson(apiUrl(videoId, "complete"), { transcoded_upload_session_id: transcodedUploadSessionId, files });
    }

    async function doUploadLoop(): Promise<void> {
        const videoId = state.videoId;
        const transcodedUploadSessionId = state.transcodedUploadSessionId;
        if (!videoId || !transcodedUploadSessionId) throw new Error("Upload session information is missing.");

        const run: UploadRun = { controller: new AbortController(), stopped: false };
        currentRun = run;
        state.status = "uploading";
        state.error = null;
        startSpeedTracking();

        try {
            for (let start = 0; start < state.files.length; start += batchSize) {
                if (run.stopped) return;

                const batch = state.files.slice(start, start + batchSize);
                const unfinished = batch.filter(f => !isDone(f));
                if (unfinished.length === 0) continue;

                // Only presign files that still need a PUT.
                const needUrls = unfinished.filter(f => f.status !== "uploaded");
                await requestUploadUrls(videoId, transcodedUploadSessionId, needUrls, run.controller.signal);
                if (run.stopped) return;

                await uploadWithWorkerPool(videoId, transcodedUploadSessionId, unfinished, run);
                if (run.stopped) return;

                if (unfinished.some(f => f.status === "failed" || !f.recorded)) {
                    state.status = "failed";
                    state.error = "One or more files failed to upload.";
                    stopSpeedTracking();
                    return;
                }
            }
        
            if (run.stopped) return;

            // Past this point Pause is disabled, so the backend can't end up
            // COMPLETED while the UI shows "paused".
            completing = true;
            try {
                await complete(videoId, transcodedUploadSessionId);
            } finally {
                completing = false;
            }
            state.status = "completed";
            stopSpeedTracking();
        } catch (error) {
            console.error("Upload loop failed:", error);
            if (run.stopped) return;
            state.status = "failed";
            state.error = error instanceof Error ? error.message : "Upload failed";
            stopSpeedTracking();
        }
    }

    function runUploadLoop(): Promise<void> {
        loopPromise = doUploadLoop();
        return loopPromise;
    }

    /** Shared batch/presign/upload loop, used by both `start()` and `resume()`. */
    // async function runUploadLoop(): Promise<void> {
    //     const videoId = state.videoId;
    //     const transcodedUploadSessionId = state.transcodedUploadSessionId;
    //     if (!videoId || !transcodedUploadSessionId) {
    //         throw new Error("Upload session information is missing.");
    //     }

    //     stopping = false;
    //     abortController = new AbortController();
    //     state.status = "uploading";
    //     state.error = null;
    //     startSpeedTracking();

    //     try {
    //         for (let start = 0; start < state.files.length; start += batchSize) {
    //             if (stopping) return;

    //             const batch = state.files.slice(start, start + batchSize);
    //             const pendingBatch = batch.filter(file => file.status !== "uploaded");
    //             if (pendingBatch.length === 0) continue;

    //             await requestUploadUrls(videoId, transcodedUploadSessionId, pendingBatch);
    //             await uploadWithWorkerPool(videoId, transcodedUploadSessionId, pendingBatch);

    //             if (pendingBatch.some(file => file.status === "failed")) {
    //                 state.status = "failed";
    //                 state.error = "One or more files failed to upload.";
    //                 stopSpeedTracking();
    //                 return;
    //             }
    //         }

    //         if (!stopping) {
    //             await complete(videoId, transcodedUploadSessionId);
                
    //             // later addition
    //             // If someone pauses while the completion request is in progress, the upload might incorrectly become completed.
    //             // At minimum:
    //             if (stopping) return;
                
    //             state.status = "completed";
    //             stopSpeedTracking();
    //         }
    //     } catch (error) {
    //         if (stopping) return;
    //         state.status = "failed";
    //         state.error = error instanceof Error ? error.message : "Upload failed";
    //         stopSpeedTracking();
    //     }
    // }

    /** Begins a fresh upload. `videoId` / `uploadSessionId` must already exist (see your /new-upload-record step). */
    async function start(entries: FolderEntry[], options: UploadOptions): Promise<void> {
        if (state.status === "uploading" || state.status === "paused") {  // second condition is later addition
            throw new Error("An upload is already running.");
        }

        // later addition
        if (!entries.length) {
            throw new Error("No files selected.");
        }

        // later addition
        if (!options.videoId || !options.transcodedUploadSessionId) {
            throw new Error("Upload session information is missing.");
        }

        initializeFiles(entries);
        state.folderName = options.folderName ?? null;
        state.videoId = options.videoId;
        state.transcodedUploadSessionId = options.transcodedUploadSessionId;
        batchSize = options.batchSize ?? DEFAULT_BATCH_SIZE;
        concurrency = options.concurrency ?? DEFAULT_CONCURRENCY;
        maxRetries = options.maxRetries ?? DEFAULT_MAX_RETRIES;

        await runUploadLoop();
    }

    function pause(): void {
        if (state.status !== "uploading" || completing || !currentRun) return;

        // stopping = true;
        // abortController?.abort();
        currentRun.stopped = true;
        currentRun.controller.abort();
        state.status = "paused";
        stopSpeedTracking();

        if (state.videoId && state.transcodedUploadSessionId) {
            pauseRequest = postWithQuery(apiUrl(state.videoId, "pause"), {
                transcoded_upload_session_id: state.transcodedUploadSessionId
            }).catch(
                error => console.error("Failed to notify backend of pause:", error),
            );
        }
    }

    /**
     * Resumes without resetting progress. The backend doesn't hand back a list of
     * already-uploaded files on /resume -- that reconciliation happens inside
     * requestUploadUrls, via presign-batch's `already_uploaded` flag -- so this
     * just flips the session back to UPLOADING and re-enters the normal loop.
     */
    async function resume(): Promise<void> {
        if (state.status !== "paused" || resuming) return;
        if (!state.videoId || !state.transcodedUploadSessionId) {
            throw new Error("Upload session information is missing.");
        }

        resuming = true;
        let ready = false;

        try {
            await pauseRequest;     // make sure /pause landed before /resume
            await loopPromise;      // let the paused loop's in-flight record calls finish
            if (state.status !== "paused") return;   // cancelled while waiting

            try {
                await postWithQuery(apiUrl(state.videoId, "resume"), {
                    transcoded_upload_session_id: state.transcodedUploadSessionId,
                });
                ready = true;
            } catch (error) {
                state.error = error instanceof Error ? error.message : "Could not resume the upload.";
            }
        } finally {
            resuming = false;
        }

        if (ready) await runUploadLoop();
    }

    function cancel(): void {
        // same guard as pause, so a cancel can't race the final /complete
        if (completing) return;

        if (currentRun) {
            currentRun.stopped = true;
            currentRun.controller.abort();
        }

        for (const file of state.files) {
            if (file.status !== "uploaded") file.status = "cancelled";
        }
        state.status = "cancelled";
        stopSpeedTracking();

        if (state.videoId && state.transcodedUploadSessionId) {
            // Note: the backend's abort() is currently unimplemented (`pass`), so
            // this won't actually clean up records server-side yet.
            postWithQuery(apiUrl(state.videoId, "abort"), { transcoded_upload_session_id: state.transcodedUploadSessionId }).catch(
                error => console.error("Failed to notify backend of cancel:", error),
            );
        }
    }

    const uploadedBytes = $derived(
        state.files.reduce((total, file) => total + file.uploadedBytes, 0),
    );

    const progress = $derived.by(() => {
        if (state.totalBytes === 0) return 0;
        return Math.round((uploadedBytes / state.totalBytes) * 100);
    });

    const uploadedFileCount = $derived(
        state.files.filter(file => file.status === "uploaded").length,
    );

    const failedFileCount = $derived(
        state.files.filter(file => file.status === "failed").length,
    );

    // Getters, not plain properties: returning a $derived directly would capture its
    // initial value once and never update. Callers still just write `uploader.progress`.
    return {
        state,
        get progress() {
            return progress;
        },
        get uploadedBytes() {
            return uploadedBytes;
        },
        get uploadedFileCount() {
            return uploadedFileCount;
        },
        get failedFileCount() {
            return failedFileCount;
        },
        start,
        pause,
        resume,
        cancel,
    };
}

export type TranscodedFolderUploader = ReturnType<typeof createTranscodedFolderUploader>;
