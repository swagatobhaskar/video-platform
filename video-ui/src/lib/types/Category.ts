type CategoryVideo = {
    id: string;
    title: string;
    thumbnail_key: string;
}

export type Category = {
    id: string;
    name: string;
    created_at: string;
    updated_at: string;
    r2_category_image_key?: string | null;
    videos: CategoryVideo[];
}

export type CategoryDetail = Category & {
    videos: CategoryVideo[];
}
