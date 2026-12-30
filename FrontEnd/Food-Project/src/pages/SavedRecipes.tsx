import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { api, ApiError } from "../components/api";
import { Recipe } from "../types/recipe";
import FoodCard from "../components/UI/FoodCard";

type ActiveTab = "saved" | "created";

interface SavedRecipesResponse {
    saved_recipes?: Array<Recipe>;
    total?: number;
    pages?: number;
    current_page?: number;
    has_next?: boolean;
    has_prev?: boolean;
}

interface CreatedRecipesResponse {
    created_recipes?: Array<Recipe>;
    total?: number;
    pages?: number;
    current_page?: number;
    has_next?: boolean;
    has_prev?: boolean;
}

function SavedRecipes() {
    const [activeTab, setActiveTab] = useState<ActiveTab>("saved");

    // Saved recipes state
    const [savedRecipes, setSavedRecipes] = useState<Recipe[]>([]);
    const [savedPage, setSavedPage] = useState<number>(1);
    const [savedPagination, setSavedPagination] = useState({
        total: 0,
        pages: 1,
        hasNext: false,
        hasPrev: false,
    });

    // Created recipes state
    const [createdRecipes, setCreatedRecipes] = useState<Recipe[]>([]);
    const [createdPage, setCreatedPage] = useState<number>(1);
    const [createdPagination, setCreatedPagination] = useState({
        total: 0,
        pages: 1,
        hasNext: false,
        hasPrev: false,
    });

    const [isLoading, setIsLoading] = useState<boolean>(true);
    const [error, setError] = useState<string | null>(null);

    async function fetchSavedRecipes(pageNum: number) {
        setIsLoading(true);
        setError(null);
        try {
            const data = await api<SavedRecipesResponse>(
                `/user/saved-recipes?page=${pageNum}`,
                { method: "GET" }
            );
            setSavedRecipes(data.saved_recipes ?? []);
            setSavedPagination({
                total: data.total ?? 0,
                pages: data.pages ?? 1,
                hasNext: Boolean(data.has_next),
                hasPrev: Boolean(data.has_prev),
            });
        } catch (err) {
            setError(
                err instanceof ApiError
                    ? err.message
                    : "Failed to fetch saved recipes."
            );
        } finally {
            setIsLoading(false);
        }
    }

    async function fetchCreatedRecipes(pageNum: number) {
        setIsLoading(true);
        setError(null);
        try {
            // Update this path if your backend route is named differently
            const data = await api<CreatedRecipesResponse>(
                `/user/created-recipes?page=${pageNum}`,
                { method: "GET" }
            );
            setCreatedRecipes(data.created_recipes ?? []);
            setCreatedPagination({
                total: data.total ?? 0,
                pages: data.pages ?? 1,
                hasNext: Boolean(data.has_next),
                hasPrev: Boolean(data.has_prev),
            });
        } catch (err) {
            setError(
                err instanceof ApiError
                    ? err.message
                    : "Failed to fetch your created recipes."
            );
        } finally {
            setIsLoading(false);
        }
    }

    useEffect(() => {
        if (activeTab === "saved") {
            fetchSavedRecipes(savedPage);
        }
    }, [activeTab, savedPage]);

    useEffect(() => {
        if (activeTab === "created") {
            fetchCreatedRecipes(createdPage);
        }
    }, [activeTab, createdPage]);

    const currentRecipes = activeTab === "saved" ? savedRecipes : createdRecipes;
    const currentPage = activeTab === "saved" ? savedPage : createdPage;
    const currentPagination =
        activeTab === "saved" ? savedPagination : createdPagination;
    const setCurrentPage =
        activeTab === "saved" ? setSavedPage : setCreatedPage;

    return (
        <div className="flex flex-col w-full min-h-screen box-border mx-auto px-[3%] py-8 gap-8 font-display text-[#183C04]">
            {/* Header & Tabs */}
            <div className="flex flex-col gap-4 border-b border-[#EBE5D8] pb-4">
                <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2">
                    <div>
                        <h1 className="text-3xl font-bold">My Recipes</h1>
                        <p className="text-sm text-[#183C04]/70">
                            {currentPagination.total}{" "}
                            {currentPagination.total === 1 ? "recipe" : "recipes"}{" "}
                            {activeTab === "saved" ? "saved" : "created"}
                        </p>
                    </div>
                </div>

                {/* Category Toggle */}
                <div className="flex justify-between items-center">
                    <div className="flex gap-2">
                        <button
                            type="button"
                            onClick={() => setActiveTab("saved")}
                            className={`px-5 py-2 rounded-full text-sm font-semibold cursor-pointer transition-colors ${
                                activeTab === "saved"
                                    ? "bg-[#183C04] text-white"
                                    : "bg-[#F1F2E9] text-[#183C04] border border-[#D3D3D3] hover:bg-[#e4e6d8]"
                            }`}
                        >
                            Saved Recipes
                        </button>
                        <button
                            type="button"
                            onClick={() => setActiveTab("created")}
                            className={`px-5 py-2 rounded-full text-sm font-semibold cursor-pointer transition-colors ${
                                activeTab === "created"
                                    ? "bg-[#183C04] text-white"
                                    : "bg-[#F1F2E9] text-[#183C04] border border-[#D3D3D3] hover:bg-[#e4e6d8]"
                            }`}
                        >
                            Created by Me
                        </button>
                    </div>

                    <Link
                        to={activeTab === "saved" ? "/recipes" : "/recipes/submit"}
                        className="text-sm font-semibold text-[#C1622D] hover:underline translate-y-5"
                    >
                        {activeTab === "saved"
                            ? "Browse more recipes →"
                            : "+ Submit a new recipe"}
                    </Link>
                </div>
            </div>

            {/* Error Banner */}
            {error && (
                <div className="bg-red-100 text-red-700 px-4 py-2 rounded-xl text-sm flex items-center justify-between">
                    <span>{error}</span>
                    <button
                        type="button"
                        onClick={() =>
                            activeTab === "saved"
                                ? fetchSavedRecipes(savedPage)
                                : fetchCreatedRecipes(createdPage)
                        }
                        className="underline font-semibold cursor-pointer"
                    >
                        Retry
                    </button>
                </div>
            )}

            {/* Loading vs Empty vs Grid */}
            {isLoading ? (
                <div className="flex items-center justify-center min-h-[40vh] text-lg">
                    Loading {activeTab === "saved" ? "saved" : "created"} recipes...
                </div>
            ) : !error && currentRecipes.length === 0 ? (
                <div className="flex flex-col items-center justify-center gap-4 py-16 bg-[#FFFDF7] border border-[#EBE5D8] rounded-2xl text-center px-6">
                    <p className="text-xl font-semibold">
                        {activeTab === "saved"
                            ? "No saved recipes yet"
                            : "You haven't created any recipes yet"}
                    </p>
                    <p className="text-md text-[#183C04]/70 max-w-md">
                        {activeTab === "saved"
                            ? "Save recipes from the browse page so you can quickly find them here later."
                            : "Extract a recipe from a link or add one manually to see it here."}
                    </p>
                    <Link
                        to={activeTab === "saved" ? "/recipes" : "/recipes/submit"}
                        className="px-6 py-2.5 bg-[#183C04] text-white rounded-full text-sm font-medium hover:bg-[#122e03]"
                    >
                        {activeTab === "saved" ? "Explore Recipes" : "Create a Recipe"}
                    </Link>
                </div>
            ) : (
                <ul className="flex items-center-safe gap-10 flex-wrap justify-center">
                    {currentRecipes.map((recipe) => (
                        <li key={recipe.recipe_id} className="[--card-size:14px]">
                            <FoodCard
                                recipe={recipe}
                                title={recipe.title}
                                image_url={recipe.image_url}
                                rating={recipe.rating}
                                total_time={recipe.total_time}
                                servings={recipe.servings}
                                missing_ingredients={0}
                                pantry_ratio={0.9}
                                recipe_id={recipe.recipe_id}
                            />
                        </li>
                    ))}
                </ul>
            )}

            {/* Pagination Controls */}
            {!isLoading && currentPagination.pages > 1 && (
                <div className="flex items-center justify-center gap-4 pt-4">
                    <button
                        type="button"
                        disabled={!currentPagination.hasPrev}
                        onClick={() => setCurrentPage((p) => p - 1)}
                        className="px-4 py-2 rounded-full border border-[#D3D3D3] bg-[#F1F2E9] text-sm font-medium disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
                    >
                        Previous
                    </button>
                    <span className="text-sm font-semibold">
                        Page {currentPage} of {currentPagination.pages}
                    </span>
                    <button
                        type="button"
                        disabled={!currentPagination.hasNext}
                        onClick={() => setCurrentPage((p) => p + 1)}
                        className="px-4 py-2 rounded-full border border-[#D3D3D3] bg-[#F1F2E9] text-sm font-medium disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
                    >
                        Next
                    </button>
                </div>
            )}
        </div>
    );
}

export default SavedRecipes;