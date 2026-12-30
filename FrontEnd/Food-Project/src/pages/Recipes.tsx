// @ts-ignore
import "../css/recipes.css";
import axios from 'axios';
import { ReactElement, useEffect, useState, useRef } from "react";
import { NavigateFunction, useLocation, Link } from "react-router-dom";
import { SuggestedRecipes, Recipe } from "../types/recipe";
import useDebounce from "../components/hooks/useDebounce";
import FoodCard from "../components/UI/FoodCard";
import SearchBar from "../components/SearchBar";
import ErrorMessage from "../components/UI/ErrorMessage";
// @ts-ignore
import NathanGIF from "../assets/gifs/nathan-hungry.gif"
import { FaSearch } from "react-icons/fa";
import { useNavigate } from "react-router-dom";
import { BiFoodMenu } from "react-icons/bi";

const recipKeepApi = axios.create({
    baseURL: "/api"
})

function displayRecipes(recipes: Recipe[]): Array<ReactElement> {
    const recipeCards = recipes.map(
        recipe => 
            <li key={recipe.recipe_id} className="[--card-size:14px]">
                <FoodCard 
                    recipe={recipe}
                    title={recipe.title}
                    image_url={recipe.image_url}
                    rating={recipe.rating} 
                    total_time={recipe.total_time} 
                    servings={recipe.servings} 
                    // need pantry info here
                    missing_ingredients={0} 
                    pantry_ratio= {0.9}
                    recipe_id={recipe.recipe_id}/>
            </li>
    )
    return recipeCards
}

function displaySuggestedRecipes(recipes: SuggestedRecipes[], navigate:NavigateFunction): React.ReactNode {
    
    const handleViewRecipe = (recipe_id: number) => {
        navigate(`/recipe/${recipe_id}`);
    };

    const suggestedRecipeResults = 
    <ul className="absolute flex flex-col bg-[#FFFDF7] border border-[#EBE5D8] shadow-sm font-display gap-1 w-full mx-auto rounded-4xl p-4 pt-13 text-[#183C04] -mt-[44px] z-1">
        {
            recipes.map(
                recipe => 
                    <li key={recipe.recipe_id}>
                        <button 
                            className="flex gap-3 items-center ease-in-out hover:bg-[#F1F2E9] rounded-2xl p-1 hover:cursor-pointer w-full"
                            onClick={() => handleViewRecipe(recipe.recipe_id)}>
                            <FaSearch className="text-[#C1622D]"/>
                            <p>
                                {recipe.title}
                            </p>
                        </button>
                    </li>
            )
        }
    </ul>
    return suggestedRecipeResults
}

function Recipes() {
    const location = useLocation();
    const navigate = useNavigate();

    const [recipes, setRecipes] = useState<Recipe[]>([]);
    const [error, setError] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState<boolean>(true);
    const [searchTerm, setSearchTerm] = useState<string>('');
    const [suggestedRecipes, setSuggestedRecipes] = useState<SuggestedRecipes[]>([]);
    const [suggestedDisplayOpen, setSuggestedDisplayOpen] = useState<boolean>(false);
    const searchContainerRef = useRef<HTMLDivElement | null>(null);
    
    const debouncedSearchValue = useDebounce(searchTerm, 300);

    const suggestedAbortRef = useRef<AbortController | null>(null);
    const mainRecipesAbortRef = useRef<AbortController | null>(null);
    
    async function loadRecipes(query: string) {
        // Close suggestion display
        setSuggestedDisplayOpen(false)

        // Cancel stale/old recipe requests
        if (mainRecipesAbortRef.current) {
            mainRecipesAbortRef.current.abort();
        }
        const controller = new AbortController();
        mainRecipesAbortRef.current = controller;
        const currentSignal = controller.signal;

        setError(null);
        setIsLoading(true);

        try {
            if (query == '') {
                const response = await recipKeepApi.get('/recipes', {signal: currentSignal})
                setRecipes(response.data.recipes)
            }
            else {
                const response = await recipKeepApi.get(`/recipes/search?title=${encodeURIComponent(query)}`, {signal: currentSignal})
                setRecipes(response.data.recipes)
            }
        } catch(err) {
            // Ignore cancelled stale requests
            if (axios.isCancel(err)) {
                console.log("Previous main recipe search canceled");
                return;
            }
            if (err instanceof Error) {
                setError(err.message)
            }
            else {
                setError(`Something went wrong! Details: ${err}`)
            }
        } finally {
            if (mainRecipesAbortRef.current?.signal === currentSignal) {
                setIsLoading(false);
            }
        }
    }

    async function loadSuggestedRecipes(query: string) {
        // Cancel stale/old requests
        if (suggestedAbortRef.current) {
            suggestedAbortRef.current.abort();
        }

        // If empty, clear suggestions and stop function
        if (!query.trim()) {
            setSuggestedRecipes([]);
            return;
        }

        suggestedAbortRef.current = new AbortController();

        try {
            const response = await recipKeepApi.get(`/recipes/suggest?title=${encodeURIComponent(query)}`, {signal: suggestedAbortRef.current.signal })
            setSuggestedRecipes(response.data.recipes)
        } catch (err) {
            if (axios.isCancel(err)) {
                console.log("Previous search suggestion req. canceled")
                return;
            }

            if (err instanceof Error) {
                setError(err.message)
            } else {
                setError(`Something went wrong! Details: ${err}`)
            }
        }
    }

    // Load in default recipes
    useEffect(() => {
        loadRecipes('');
        setSearchTerm('');

        return () => {
            suggestedAbortRef.current?.abort();
            mainRecipesAbortRef.current?.abort();
        }
    }, [location.key]);

    // Debounce passed in with listener
    useEffect(() => {
        if (debouncedSearchValue.trim().length > 0) {
            loadSuggestedRecipes(debouncedSearchValue);
            setSuggestedDisplayOpen(true)
        } else {
            setSuggestedRecipes([]);
            setSuggestedDisplayOpen(false)
        }

        return () => {
            suggestedAbortRef.current?.abort();
        }
    }, [debouncedSearchValue]);

    // Listener for outside suggestion box clicks to close box
    useEffect(() => {
        function handleClickOutside(event: MouseEvent) {
            if (
                searchContainerRef.current && 
                !searchContainerRef.current.contains(event.target as Node)
            ) {
                setSuggestedDisplayOpen(false);
            }
        }

        document.addEventListener("mousedown", handleClickOutside);
        return () => {
            document.removeEventListener("mousedown", handleClickOutside);
        };
    }, []);

    if (error) {
        return (
            <ErrorMessage err={error}/>

        )
    }

    return (
        <div className="relative flex flex-col min-h-screen box-border mx-auto pt-[3%] gap-10 pb-[3%]">
            
            {/* Link to submit a recipe */}
            <div className="flex flex-col w-fit mx-auto items-center gap-3">
                <p className="text-center font-display text-[#183C04] font-bold text-3xl">Browse over 100+ community submitted recipes!</p>
                <Link to={'/recipes-submit'} className="flex gap-2 items-center px-5 py-2 bg-[#183C04] hover:bg-[#122e03] text-white font-display font-medium text-sm rounded-full shadow-sm" >
                    <BiFoodMenu className="h-4.5 w-4.5"/>
                    <p>
                    Or, click here to submit a recipe!
                    </p>
                </Link>
            </div>

            {/* SEARCHBAR NAV */}
            <div ref={searchContainerRef} className="relative w-full max-w-xl mx-auto">
                <div className="relative z-10">
                    <SearchBar value={searchTerm} onChange={setSearchTerm} onSearch={loadRecipes} onFocus={() => setSuggestedDisplayOpen(true)}/>
                </div>
                <div>
                    {
                    (suggestedDisplayOpen) && suggestedRecipes.length >= 1 ? (
                        displaySuggestedRecipes(suggestedRecipes, navigate)
                    ) : (
                        <></>
                    )
                }
                </div>
            </div>
            
            {/* ERROR DISPLAY */}
            {error && 
                <ErrorMessage err={'ee'}/>
                } 

            {/* RECIPE CARD DISPLAY */}
            <ul className="flex items-center gap-10 flex-wrap justify-center">
                {recipes.length >=1  || isLoading ? (
                    displayRecipes(recipes)
                ) : (
                    <div className="flex flex-col items-center font-display text-xl text-[#183C04] gap-4">
                        <img src={NathanGIF} width={400}/>
                        <p> Womp Womp. No recipe results</p>
                    </div>
                )
                }
            </ul>
        </div>
    );
}

export default Recipes