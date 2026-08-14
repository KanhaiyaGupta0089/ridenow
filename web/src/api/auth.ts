import { api } from "./client";
import type { Role, TokenResponse } from "../types";

export function signup(email: string, password: string, role: Role) {
  return api.post("/auth/signup", { email, password, role });
}

export function login(email: string, password: string) {
  return api.post<TokenResponse>("/auth/login", { email, password });
}
