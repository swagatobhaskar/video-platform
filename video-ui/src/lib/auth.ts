import { resolve } from '$app/paths'
import { goto } from "$app/navigation";
import { apiFetch } from "./api";
import {  user, authReady } from './user';

export async function loadUser() {
    const res = await apiFetch('/api/user'); // use your real "current user" endpoint
    user.set(res.ok ? await res.json() : null);
    authReady.set(true);
}

export async function login(identifier: string, password: string) {  // email: string, username: string
    const res = await fetch('/api/auth/login', {
        method: "POST",
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            identifier: identifier.trim(),
            password 
        })
    });
    if (res.status === 401) {throw new Error("Invalid username/email or password");}
    if (!res.ok) throw new Error('Login failed, please try again');
    await loadUser();
}

export async function logout() {
    await apiFetch('/api/auth/logout', { method: 'POST' }).catch(() => {});
    user.set(null);
    await goto(resolve('/auth/login'))
}
