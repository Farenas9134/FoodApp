import { useState } from "react";
import { api, ApiError } from "../components/api"
import IngredientSelector from "../components/IngredientSelector";

function Pantry(){
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);
    const [ingredientIDs, setIngredientIDs] = useState<number[]>([]);
    const [recipes, setRecipes] = useState("");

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
                    ingredients: ingredientIDs
                }),
            });

            // console.log(ingredientIDs);
            console.log(data.message);

            // Fetching matched recipes
            await api<{message:string}>("/pantry", {
                method: "GET"
            })

            // Deleting ingredients from pantry
            await api<{message:string}>("/pantry", {
                method: "DELETE",
                body: JSON.stringify({
                    ingredients: ingredientIDs
                }),
            })

            // SHOULD PROBABLY CHANGE FLOW SO 3 DIFFERENT ROUTES
            // DON'T NEED TO BE CALLED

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
                    {loading ? "Retrieving recipes..." : "Submit ingredients"}
                </button>
            </form>
                
        </div>
    )
}

export default Pantry;