
type MetadataFields = {
    title: string,
    description: string,
    category_id: string | null,
    language: "hindi" | "bengali",
    series_id: string | null,
    episode_number: number | null,
    transcript: string,
    transcript_code: "bn" | "hi",
    // seo_tags: string[],  // make it 'keywords'
    publication_status: "draft" | "published",
    meta_title: string,
    meta_description: string,
    thumbnail_alt_text: string,
    seo_summary_en: string,
    focus_keywords: string[],
    secondary_keywords: string[],
    search_intent: string,
}

export function MetadataFormController() {
    /**
     * Responsibilities:
     * 1. Auto-save
     * 2. Ensure every field is filled
     * 3. Validation
     */

    const formData = $state<MetadataFields>({
        title: '',
        description: '',
        // category_id: '',
        category_id: null,      // was ''
        language: 'bengali',
        // series_id: '',
        series_id: null,
        episode_number: null,
        transcript: '',
        transcript_code: 'bn',
        publication_status: "draft",
        meta_title: '',
        meta_description: '',
        thumbnail_alt_text: '',
        seo_summary_en: '',
        // seo_tags: [],
        focus_keywords: [],  // using [''] gives you an empty keyword chip
        secondary_keywords: [],
        search_intent: '',
    });

    function populate(data: Partial<MetadataFields> | null | undefined) { // & Record<string, unknown>) {
        if (!data) return;
    // This ensures that any incoming keys match the known fields of MetadataFields,
    // while still allowing optional or extra API properties if needed.
        // Object.assign(formData, {
        //     ...data,
        //     meta_title: data.meta_title ?? data.title ?? '',
        //     meta_description: data.meta_description ?? data.description ?? '',
        // });
        Object.assign(formData, {
            // Backend nulls would otherwise overwrite the defaults.
            title: data.title ?? '',
            description: data.description ?? '',
            category_id: data.category_id ?? null,
            language: data.language ?? 'bengali',
            series_id: data.series_id ?? null,
            episode_number: data.episode_number ?? null,
            transcript: data.transcript ?? '',      // the template calls transcript.length
            transcript_code: data.transcript_code ?? 'bn',
            publication_status: data.publication_status ?? 'draft',
            meta_title: data.meta_title ?? data.title ?? '',
            meta_description: data.meta_description ?? data.description ?? '',
            thumbnail_alt_text: data.thumbnail_alt_text ?? '',
            seo_summary_en: data.seo_summary_en ?? '',
            // seo_tags: data.seo_tags ?? [],
            focus_keywords: data.focus_keywords ?? [],
            secondary_keywords: data.secondary_keywords ?? [],
            search_intent: data.search_intent ?? '',
        });
    }

    return {
        formData,
        populate,
    }
}