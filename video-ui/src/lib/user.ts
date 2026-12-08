import { writable } from "svelte/store";

export type User = { id: string, username: string, email: string, role: 'admin' | 'user'};

export const user = writable<User | null>(null);

export const authReady = writable(false);   // true once the first "who am I?" check is done

