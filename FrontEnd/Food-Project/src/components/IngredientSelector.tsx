// @ts-ignore
import "../css/IngredientSelector.css";
import { useState, useEffect } from 'react';
import { api, ApiError } from "../components/api"

type Ingredient = {
    id: number,
    name: string
}

type FoodCategory = {
    category: string,
    id: number,
    ingredients: Ingredient[]
}

type IngredientSelectorProps = {
  onSelectionChange: (ids: number[]) => void;
};

function IngredientSelector({onSelectionChange,}: IngredientSelectorProps) {
    const [categories, setCategories] = useState<FoodCategory[]>([]);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);
    const [selectedIngredientIDs, setSelectedIngredientIDs] = useState<number[]>([]);

    useEffect(() => {

        async function fetchCategories() {
            setError("");
            setMessage("");
            setLoading(true);

            try {
                const data = await api<{categories:FoodCategory[]}>("/categories");

                setCategories(data.categories);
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

        fetchCategories();

    }, []);

    async function handleIngredientChange(
        ingredientID: number,
        checked: boolean
    ) {
        setSelectedIngredientIDs((prev) => {
            // All checked ingredients are added to list
            const updatedIDs = checked
                ? [...prev, ingredientID]
                : prev.filter((id) => id !== ingredientID);
            
                onSelectionChange(updatedIDs);

                return updatedIDs;
        });

        console.log(selectedIngredientIDs);
    }

    return(
        <div>
            <option value="">Select recipe ingredients</option>

            {categories.map((category) => (
            <label key={category.id}>
                <label>{category.category}</label>

                <div className='ingredient-options'>
                    {category.ingredients.map((ingredient) => (
                        <label key={ingredient.id} className="ingredient-option">
                            <input 
                                type="checkbox"
                                checked={selectedIngredientIDs.includes(ingredient.id)}
                                onChange={(e) => 
                                    handleIngredientChange(ingredient.id, e.target.checked)
                                }
                            />
                            {ingredient.name}
                        </label>
                    ))}
                </div>
            </label>
            ))}
        </div>
    )
}

export default IngredientSelector;