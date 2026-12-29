import { useState } from "react";
import { api, ApiError } from "../components/api"
import IngredientSelector from "../components/IngredientSelector";

function Pantry(){
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);
    const [ingredientIDs, setIngredientIDs] = useState<number[]>([]);

    async function handleSubmit(e: Parameters<NonNullable<React.ComponentProps<"form">["onSubmit"]>>[0]) {
        e.preventDefault();
        setError("");
        setMessage("");

        setLoading(true);
        
        try {
            // Temporarily adding ingredients to a user's pantry
            const data = await api<{message:string}>("/pantry", {
                method: "POST",
                body: JSON.stringify({
                    ingredient_ids: ingredientIDs
                })
            });

            console.log(data.message);

            // Fetching matched recipes
            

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
        <div>
            <h1> Pantry </h1>

            <IngredientSelector
                onSelectionChange={setIngredientIDs} 
            />

            <form onSubmit={handleSubmit}>
                <button type="submit" disabled={loading}>
                    Submit Ingredients
                </button>
            </form>
                
        </div>
    )
}

export default Pantry;