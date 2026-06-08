const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

interface RequestOptions extends RequestInit {
  auth?: boolean;
}

export const api = {
  getToken: () => localStorage.getItem("token"),
  getRole: () => localStorage.getItem("role"),
  getEmail: () => localStorage.getItem("email"),
  
  setSession: (token: string, refreshToken: string, role: string, email: string) => {
    localStorage.setItem("token", token);
    localStorage.setItem("refresh_token", refreshToken);
    localStorage.setItem("role", role);
    localStorage.setItem("email", email);
  },
  
  logout: () => {
    localStorage.removeItem("token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("role");
    localStorage.removeItem("email");
  },

  request: async (endpoint: string, options: RequestOptions = {}) => {
    const headers = new Headers(options.headers || {});
    
    // Default to JSON content type
    if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
      headers.set("Content-Type", "application/json");
    }
    
    // Inject Auth Header if needed
    if (options.auth !== false) {
      const token = api.getToken();
      if (token) {
        headers.set("Authorization", `Bearer ${token}`);
      }
    }
    
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      ...options,
      headers
    });
    
    if (response.status === 401) {
      // Token expired or invalid, log out
      api.logout();
      if (window.location.pathname !== "/login" && window.location.pathname !== "/register") {
        window.location.href = "/login";
      }
      throw new Error("Unauthorized session. Please login again.");
    }
    
    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      throw new Error(errData.detail || "An error occurred");
    }
    
    // For raw responses like file downloads
    const contentType = response.headers.get("Content-Type");
    if (contentType && (contentType.includes("application/pdf") || contentType.includes("text/csv"))) {
      return response.blob();
    }
    
    return response.json();
  },

  get: (endpoint: string, options: RequestOptions = {}) => 
    api.request(endpoint, { ...options, method: "GET" }),
    
  post: (endpoint: string, body?: any, options: RequestOptions = {}) => 
    api.request(endpoint, { 
      ...options, 
      method: "POST", 
      body: body ? JSON.stringify(body) : undefined 
    })
};
