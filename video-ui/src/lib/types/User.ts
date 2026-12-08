export type User = {
    id: string;
    email: string;
    username: string | null;
    role: 'admin' | 'user';
    created_at: string;
    updated_at: string;
}