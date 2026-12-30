// @ts-ignore
import "../../css/FoodCard.css"
// @ts-ignore
import cookies from "../../assets/foodPics/cookies.svg"
// @ts-ignore
import placeholder from "../../assets/icons/recipe_card_backup.png"
import { FaStar, FaStarHalfAlt } from 'react-icons/fa';
import { CiClock2 } from 'react-icons/ci'
import { BiBookmark, BiDish, BiSolidBookmark, BiSolidDoughnutChart } from 'react-icons/bi'
import { useNavigate } from "react-router-dom";
import { useState } from "react";

import RecipeCookTimeFormat from "../../utils/RecipeCookTimeFormat"
import { Recipe } from "../../types/recipe";
import { useAuth } from "../../pages/Auth";
import { useSavedRecipes } from "../../contexts/SavedRecipesContext";

interface FoodCardProps{
    recipe?: Recipe;
    title: string;
    image_url: string;
    rating: number;
    total_time: number;
    servings: string;
    missing_ingredients?: number;
    pantry_ratio?: number;
    recipe_id: number;
}

function RecipeRatingStars({ rating }: { rating: number}) {
    return (
        <div className="recipe-rating">
            {Array.from({ length:5 }).map((_, i) => {
                const isFull: boolean = i < Math.floor(rating)
                const isHalf: boolean = !isFull && i < rating && Math.round((rating - Math.trunc(rating)) * 10)/10 >= 0.4
                // Determine if full or half star
                return (
                    <span key={i}>
                        {
                            isFull ? <FaStar fill="#F9AE67"/> :
                            isHalf ? <FaStarHalfAlt fill="#F9AE67"/>:
                            <FaStar fill="#D3D3D3"/>
                        }
                    </span>
                )
            })}
        </div>
    )
}

function FoodCard(
    { recipe, title, image_url, rating, total_time, servings, missing_ingredients, pantry_ratio, recipe_id}
    : FoodCardProps) {
    
    const [imgError, setImgError] = useState(false);
    const [isTogglingSave, setIsTogglingSave] = useState(false);
    const navigate = useNavigate();
    const { user } = useAuth();
    const { isSaved: checkIsSaved, toggleSave } = useSavedRecipes();

    const isSaved = checkIsSaved(recipe_id);

    const handleViewRecipe = () => {
        navigate(`/recipe/${recipe_id}`, { state: { recipe } });
    };

    const handleToggleSave = async (e: React.MouseEvent) => {
        e.stopPropagation();
        if (isTogglingSave) return;

        if (!user) {
            navigate("/login");
            return;
        }

        setIsTogglingSave(true);
        try {
            await toggleSave(recipe_id);
        } catch (err) {
            console.error("Failed to toggle saved recipe:", err);
        } finally {
            setIsTogglingSave(false);
        }
    };

    return (
        <div className="FoodCard">
            <div className="image-frame">
                <img
                    src={!imgError && image_url ? image_url : placeholder}
                    alt={title || "Recipe image"}
                    className={!imgError && image_url ? "card-image object-cover" : "max-w-full max-h-full object-contain"}
                    style={!imgError && image_url ? undefined : { padding: "12px", boxSizing: "border-box" }}
                    onError={() => setImgError(true)}
                />
                <button
                    type="button"
                    onClick={handleToggleSave}
                    disabled={isTogglingSave}
                    aria-label={isSaved ? "Unsave recipe" : "Save recipe"}
                    title={isSaved ? "Saved" : "Save recipe"}
                    className={`absolute top-2.5 right-2.5 p-2 rounded-full shadow-sm transition-colors cursor-pointer disabled:opacity-50 ${
                        isSaved
                            ? "bg-[#C1622D] hover:bg-[#a54f21] text-white"
                            : "bg-[#FFFDF7]/90 hover:bg-[#FFFDF7] text-[#183C04]/80 hover:text-[#C1622D]"
                    }`}
                >
                    {isSaved ? (
                        <BiSolidBookmark className="w-4 h-4" />
                    ) : (
                        <BiBookmark className="w-4 h-4" />
                    )}
                </button>
            </div>
            <div className="recipe-info">
                <div className="recipe-rating">
                    {/* 3 PLACED FOR NOW TO SEE EFFECTS. SHOULD BE NONE OR MSG IF RATING MISSING */}
                    <RecipeRatingStars rating={rating || 0} />
                </div>
                < div className="recipe-name">
                    {title || 'Recipe Name Missing'}
                </div>
                < div className="recipe-stats">
                    <div className="recipe-stats-box">
                        <CiClock2/>
                        {total_time ? RecipeCookTimeFormat(total_time) : 'N/A'}
                    </div>
                    <div className="recipe-stats-box">
                        <BiDish/>
                        {servings || 'N/A'}
                    </div>
                </div>
            </div>
            <div className="pantry-info">
                <div>
                    <BiSolidDoughnutChart size={"2.5em"}/>
                </div>
                <div className="pantry-text">
                    <div className="pantry-ratio">
                        pantry ratio: {pantry_ratio || 'N/A'}
                    </div>
                    missing ingredients: {missing_ingredients ?? 'N/A'}
                </div>
            </div>
            <button 
                type="button"
                className="w-[90%] h-[2.5em] bg-[#183C04] text-white flex items-center justify-center text-[1em] rounded-[0.625em] shadow-[0_0.375em_0.25em_grey]> hover:bg-green-700 hover:scale-105 hover:cursor-pointer" 
                onClick={handleViewRecipe}>
                    View Recipe
            </button>
        </div>
    )
}

export default FoodCard