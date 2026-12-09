# ReciKeep Frontend Pages Documentation

## components

### api.ts

Params: 
```typescript
<T = unknown>
```
Need to specify type along with parameter name (see example usage below)

Fetch wrapper, uses default fetch but takes care of errors nicely

Every request to the backend goes through this

- Sends credentials by including
```typescript
credentials: "include"
```
in the request so that the browser attaches and stores cookies
- Requests that are POST/PUT/DELETE, the wrapper adds the `"X-CSRF-Token"` header or calls the `/csrf` route first if there is no token

```typescript
async function fetchCsrf(): Promise<string> {
  const res = await fetch(`${API}/csrf`, { credentials: "include" });
  const data = await res.json();
  csrfToken = data.csrf_token;
  return csrfToken!;
}
```
- Updates the stored token if any response contains `csrf_token`

```typescript
export function setCsrfToken(token: string | undefined) {
  if (token) csrfToken = token;
}
```

- Failed responses and other errors are converted into `ApiError` with server's message and status code so errors can be cleanly shown or error 401 is checked for

```typescript
export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}
```

Example Usage:

```typescript
const data = await api<{ message: string}>('/reset-password', {
    method: "POST",
    body: JSON.stringify({
        token,
        password
    }),
});

const data = await api<{ message:string }>("/forgot-password", {
    method: "POST",
    body: JSON.stringify({
        email
    }),
});
```

### Auth.tsx

Keeps track of who is logged in and provides authentication information like id, name, email.

- When a user first logs in, `/me` is called to check whether the current user's cookie is still valid; the session cookie is HttpOnly so need to send a request to the backend to know its validity

- React Context allows components to access shared information and fixes the problem of prop drilling --> shared storage location for authentication information

```typescript
const AuthContext = createContext<AuthContextType | null>(null);
```

- `AuthProvider` is a React component that provides authentication information to all components nested inside it.

Example:

```typescript
function App() {
  return (
    <AuthProvider>
      <Navbar />
      <Routes />
    </AuthProvider>
  );
}
```

This means `Navbar` and `Routes` now access the authentication context

