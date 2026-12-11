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

- When the app first loads, `/me` is called to check whether the current user's cookie is still valid; the session cookie is HttpOnly so need to send a request to the backend to know its validity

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

This means `Navbar` and `Routes` now access the authentication context; `user`, `loading`, `login`, and `logout` are  available to all nested components

- Upon a successful login, the authenticated user is stored using:

```typescript
setUser(d.user);
```

where `d` is the response after calling the `/login` route.

- When a user is logged out, `setUser` is set to null like so:

```typescript
setUser(null);
```

Code for both features:

```typescript
async function login(username: string, password: string, remember: boolean) {
    const d = await api<{ user: User }>("/login", {
      method: "POST",
      body: JSON.stringify({ username, password, remember }),
    });
    setUser(d.user);
  }

  async function logout() {
    await api("/logout", { method: "POST" });
    setUser(null);
  }
```

FLOW:

- `/me` is called every time a page that requires authentication is refreshed (including first load), and the browser sends the session cookie through the `api()` wrapper, Flask will identify the user and validate the session and send a response:
    - 200:
    Backend returns the user's information, sets `setUser(d.user)`
    - 401:
    Backend rejected the user, sets `setUser(null)` 
    
- Set `setLoading(false)`

Error Handling:

- Scenario A: User isn't logged in 
    - Backend returns error 401
    - Expected behavior if user doesn't have valid session
    - Error is not logged to the console

- Scenario B: Something unexpected happens
    - For example:
        - Backend is unavailable
        - Network request fails
        - 500 error is returned
    - Errors are logged with `console.error(e)`

- User is set to `setUser(null)` regardless

useAuth Hook:

- Makes it so you can write

```typescript
const { user, loading, login, logout } = useAuth();
```

rather than 

```typescript
const ctx = useContext(AuthContext);
```

- Checks whether a component is wrapped in an `AuthProvider`, if a component; if a component tries to access the context without being wrapped in an `AuthProvider`, it will not have access to authentication functionality 

### RequireAuth.tsx

Route guard (components or functions that control access to routes based on conditions like authentication, roles, or permissions and redirects unauthorize users) that wraps protected pages. While `/me` is loading, nothing shows, if a user exists, the page is shown, if a user does not exist, they are redirected to `/login`. 

NOT ENOUGH TO PROTECT, `@login_required` in the backend does the real authentication. 