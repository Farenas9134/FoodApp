import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { api } from "../components/api";
import { useAuth } from "../pages/Auth";

interface SavedRecipesContextValue {
    savedIds: Set<number>;
    isSaved: (recipeId: number) => boolean;
    toggleSave: (recipeId: number) => Promise<void>;
    isLoadingSaved: boolean;
}

const SavedRecipesContext = createContext<SavedRecipesContextValue | undefined>(undefined);

export function SavedRecipesProvider({ children }: { children: ReactNode }) {
    const { user } = useAuth();
    const [savedIds, setSavedIds] = useState<Set<number>>(new Set());
    const [isLoadingSaved, setIsLoadingSaved] = useState<boolean>(false);

    // Fetch saved IDs whenever the user logs in or refreshes; clear on logout
    useEffect(() => {
        if (!user) {
            setSavedIds(new Set());
            return;
        }

        async function loadSavedIds() {
            setIsLoadingSaved(true);
            try {
                const data = await api<{ saved_ids: number[] }>(
                    "/user/saved-recipe-ids",
                    { method: "GET" }
                );
                setSavedIds(new Set(data.saved_ids ?? []));
            } catch (err) {
                console.error("Failed to fetch saved recipe IDs:", err);
            } finally {
                setIsLoadingSaved(false);
            }
        }

        loadSavedIds();
    }, [user]);

    const isSaved = (recipeId: number) => savedIds.has(recipeId);

    const toggleSave = async (recipeId: number) => {
        const currentlySaved = savedIds.has(recipeId);
        const nextSaved = !currentlySaved;

        setSavedIds((prev) => {
            const next = new Set(prev);
            if (nextSaved) {
                next.add(recipeId);
            } else {
                next.delete(recipeId);
            }
            return next;
        });

        try {
            await api(`/user/recipes/${recipeId}`, {
                method: nextSaved ? "POST" : "DELETE",
            });
        } catch (err) {
            setSavedIds((prev) => {
                const reverted = new Set(prev);
                if (currentlySaved) {
                    reverted.add(recipeId);
                } else {
                    reverted.delete(recipeId);
                }
                return reverted;
            });
            throw err;
        }
    };

    return (
        <SavedRecipesContext.Provider value={{ savedIds, isSaved, toggleSave, isLoadingSaved }}>
            {children}
        </SavedRecipesContext.Provider>
    );
}

export function useSavedRecipes() {
    const context = useContext(SavedRecipesContext);
    if (!context) {
        throw new Error("useSavedRecipes must be used within a SavedRecipesProvider");
    }
    return context;
}