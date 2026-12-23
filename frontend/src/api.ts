import axios from 'axios'
export const API = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1' })
API.interceptors.request.use(config => {
  const token = localStorage.getItem('ww_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
export async function get<T = any>(path: string): Promise<T> { return (await API.get(path)).data }
export async function post<T = any>(path: string, body: any): Promise<T> { return (await API.post(path, body)).data }
export async function put<T = any>(path: string, body: any): Promise<T> { return (await API.put(path, body)).data }
export async function patch<T = any>(path: string, body: any): Promise<T> { return (await API.patch(path, body)).data }
export async function del<T = any>(path: string): Promise<T> { return (await API.delete(path)).data }
