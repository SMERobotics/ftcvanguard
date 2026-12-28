import {
    createContext,
    useContext,
    useState,
    useEffect,
    type ReactNode,
} from "react"

import {
    getSession,
    logOut,
    type User
} from "./auth"

type AuthContextValue = {
    user: User | null;
    loading: boolean;
    error: string | null;
    refresh: () => Promise<void>;
    logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({
    children,
}: {
    children: ReactNode
}) {
    const [user, setUser] = useState<User | null>(null)
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    async function refresh() {
        setError(null);

        try {
            setUser(await getSession());
        } catch {
            setError("Unable to verify your session.");
        } finally {
            setLoading(false);
        }
    }

    async function logout() {
        await logOut();
        setUser(null)
    }

    useEffect(() => {
        void refresh();
    }, []);

    return (
        <AuthContext.Provider value={{user, loading, error, refresh, logout}}>
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    const context = useContext(AuthContext);

    if (!context) {
        throw new Error("AuthProvider is missing.")
    }

    return context
}