type SeriesVideo = {
    id: string;
    title: string;
    thumbnail_key: string;
}

export type Series = {
    id: string;
    name: string;
    created_at: string;
    updated_at: string;
    seriesVideos: SeriesVideo[];
}