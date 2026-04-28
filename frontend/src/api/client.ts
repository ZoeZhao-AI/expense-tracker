/**
 * Axios instance pre-configured with the API base URL.
 * JWT token is attached automatically via the request interceptor.
 */
import axios from "axios"

const apiClient = axios.create({
  baseURL: "http://localhost:8000/api",
  headers: { "Content-Type": "application/json" },
})

// Attach stored JWT token to every outgoing request
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token")
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export default apiClient
