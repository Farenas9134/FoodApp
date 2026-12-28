import { useState, useEffect } from 'react';
import { api, ApiError } from "../components/api"

type Ingredient = {
    id: number,
    name: string
}

type FoodCategory = {
    id: number,
    food_category: string,
    ingredients: Ingredient[]
}

function IngredientSelector() {
    const [categories, setCategories] = useState<FoodCategory[]>([]);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        console.log("IngredientSelector mounted");

        async function fetchCategories() {
            setError("");
            setMessage("");
            setLoading(true);

            try {
                const data = await api<FoodCategory[]>("/categories");
                console.log("API response:", data);
                console.log("Is array:", Array.isArray(data));

                setCategories(data);
            } catch (error) {
                console.error("Categories request failed:", error);
                
                if (error instanceof ApiError) {
                    setError(error.message);
                } else {
                    setError("Something went wrong.");
                }
            } finally {
                setLoading(false);
            }
        }

        fetchCategories();

    }, []);

    return(
        <div>
            {categories.map((category) => (
            <div key={category.id}>
                <label>{category.food_category}</label>

                <select multiple>
                    <option value="">Select an ingredient</option>

                    {category.ingredients.map((ingredient) => (
                        <option
                            key={ingredient.id}
                            value={ingredient.id}
                        >
                            {ingredient.name}
                        </option>
                    ))}
                </select>
            </div>
            ))}
        </div>
    )
}

export default IngredientSelector;