import { useState } from "react";
import { api, ApiError } from "../components/api"
import IngredientSelector from "../components/IngredientSelector";

function Pantry(){
    // const [error, setError] = useState("");
    // const [message, setMessage] = useState("");
    // const [loading, setLoading] = useState(false);

    // async function handleSubmit(e: Parameters<NonNullable<React.ComponentProps<"form">["onSubmit"]>>[0]) {
    //     e.preventDefault();
    //     setError("");
    //     setMessage("");

    //     setLoading(true);
        
    //     try {
    //         const data = await api<FoodCategory[]>("/categories");

    //         setCategories(data);

    //     } catch (error) {
    //         if (error instanceof ApiError) {
    //             setError(error.message);
    //         } else {
    //             setError("Something went wrong.");
    //         }
    //     } finally {
    //         setLoading(false);
    //     }
    // }

    return (
        <div>
            <h1> Pantry </h1>

            <IngredientSelector />
        </div>
    )
}

export default Pantry;