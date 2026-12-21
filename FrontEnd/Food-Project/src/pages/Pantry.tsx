import { useState } from "react";
import { api, ApiError } from "../components/api"


function Pantry(){
    type Ingredient = {
        id: number,
        name: string
    }

    type FoodCategory = {
        id: number,
        food_category: string,
        ingredients: Ingredient[]
    }

    const [categories, setCategories] = useState<FoodCategory[]>([]);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    async function handleSubmit(e: Parameters<NonNullable<React.ComponentProps<"form">["onSubmit"]>>[0]) {
        e.preventDefault();
        setError("");
        setMessage("");

        setLoading(true);
        
        try {
            const data = await api<FoodCategory[]>("/categories");

            setCategories(data);

        } catch (error) {
            if (error instanceof ApiError) {
                setError(error.message);
            } else {
                setError("Something went wrong.");
            }
        } finally {
            setLoading(false);
        }
    }

    return (
        // Multiple select dropdown component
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

export default Pantry;