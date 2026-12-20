import { useState, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import RecipeForm, {RecipeFormValues } from "../components/RecipeForm"
import { api, ApiError } from "../components/api"

interface ExtractResponse {
    already_exists?: boolean;
    recipe_id?: number;
    recipe?: Partial<RecipeFormValues>;
    message?: string;
}

function RecipesSubmit() {
    const navigate = useNavigate();
    const [url, setUrl] = useState<string>("");
    const [showRecipeForm, setShowRecipeForm] = useState<boolean>(false);
    const [extractedData, setExtractedData] = useState<Partial<RecipeFormValues> | undefined>(undefined);
    const [isExtracting, setIsExtracting] = useState<boolean>(false);
    const [isSaving, setIsSaving] = useState<boolean>(false);
    const [error, setError] = useState<string | null>(null);

    // Extract Recipe template from pasted URL
    const handleExtract = async (e: React.SubmitEvent) => {
        e.preventDefault();
        if (!url.trim()) return;

        setError(null);
        setIsExtracting(true);

        try {
            const data = await api<ExtractResponse>("/recipes/extract", {
                method: "POST",
                body: JSON.stringify({ url: url.trim() }),
            });

            // If URL already extracted, navigate to recipe page
            if (data.already_exists && data.recipe_id) {
                navigate(`/recipe/${data.recipe_id}`);
                return;
            }

            if (data.recipe) {
                setExtractedData({
                    ...data.recipe,
                    source_url: data.recipe.source_url || url.trim(),
                });
                setShowRecipeForm(true)
            }
        } catch (err) {
            if (err instanceof ApiError) {
                setError(err.message);
            } else {
                setError("Failed to extract recipe from that link. Sorry!");
            }
        } finally {
            setIsExtracting(false);
        }
    }

    // Submit reviewed/edited form to create the recipe in the DB
    const handleSubmit = async (values: RecipeFormValues) => {
        setError(null);
        setIsSaving(true);

        try {
            const payload = {
                ...values,
                // convert totaltime field to an integer in minutes for now
                total_time: parseInt(values.total_time, 10) || 0
            };

            const res = await api<{message: string; recipe_id: number}>("/recipes", {
                method: "POST",
                body: JSON.stringify(payload),
            });

            if (res.recipe_id) {
                navigate(`/recipe/${res.recipe_id}`);
            } else {
                navigate("/recipes");
            }
        } catch (err) {
            if (err instanceof ApiError) {
                setError(err.message);
            } else {
                setError("Failed to save recipe.");
            }
        } finally {
            setIsSaving(false);
        }
        
    };

return (
    <div className="font-display text-[#183C04] relative flex flex-col w-[80%] min-h-screen mx-auto mt-2 py-6 gap-8">
        <header className="text-center max-w-2xl mx-auto">
            <h1 className="text-3xl sm:text-4xl font-bold tracking-tight">
                Add a Recipe
            </h1>
            <p className="text-[#183C04]/70 mt-2 text-base">
                Paste a link from Instagram, TikTok, or any recipe site to auto-fill, or enter it manually.
            </p>
        </header>

        <form onSubmit={handleExtract} className="flex flex-col items-center gap-3 w-full max-w-2xl mx-auto">
            <div className="flex w-full gap-2">
                <input
                    type="url"
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    placeholder="Insert Instagram, TikTok, or Recipe Link"
                    className="bg-white border border-[#EBE5D8] rounded-full px-4 py-2 text-lg flex-1 min-w-0"
                    disabled={isExtracting}
                />
                <button
                    type="submit"
                    disabled={isExtracting || !url.trim()}
                    className="bg-[#183C04] text-white font-medium cursor-pointer rounded-full shadow-sm px-6 py-2 hover:bg-[#122e03] disabled:opacity-50"
                >
                    {isExtracting ? "Extracting..." : "Extract"}
                </button>
            </div>

            {error && (
                <p className="text-red-700 bg-red-100 px-4 py-1.5 rounded-full text-sm">
                    {error}
                </p>
            )}

            <button
                type="button"
                onClick={() => setShowRecipeForm(prev => !prev)}
                className="bg-[#F1F2E9] border border-[#D3D3D3] cursor-pointer rounded-full px-4 py-1.5 text-sm font-medium hover:text-[#C1622D]"
            >
                {showRecipeForm ? "Hide Form" : "Manual Option"}
            </button>
        </form>

        <div className={showRecipeForm ? "block" : "hidden"}>
            <RecipeForm
                onSubmit={handleSubmit}
                initialValues={extractedData}
            />
        </div>

        {isSaving && (
            <p className="text-center font-medium text-[#183C04]">
                Saving recipe...
            </p>
        )}
    </div>
);
}

export default RecipesSubmit
