import { useState, useEffect } from "react";
import Select, {MultiValue} from 'react-select'

export type RecipeFormValues = {
    title: string;
    source_url: string;
    source_platform: string;
    created_by: string;
    description: string;
    category: string;
    servings: string;
    total_time: string;
    image_url: string;
    tags: string[];
    nutrients: string[];
    instructions: string[];
    recipe_ingredients: string[];
}

const emptyRecipe: RecipeFormValues = {
    title: "", source_url: "", source_platform: "", created_by: "",
    description: "", category: "", servings: "", total_time: "",
    image_url: "", tags: [], nutrients: [], instructions: [], recipe_ingredients: [],
};

type TagOption = {
    value: string;
    label: string;
};

const recipeTags: TagOption[] = [
    {value:'vegetarian', label: 'Vegetarian'},
    {value:'vegan', label: 'Vegan'},
    {value:'gluten-free', label: 'Gluten Free'},
    {value:'high-protein', label: 'High Protein'},
    {value:'low-calorie', label: 'Low Calorie'},
    {value:'halaal', label: 'Halaal'},
]

interface FormText {
    instructions: string,
    recipe_ingredients: string
}

const emptyFormText: FormText = {
  instructions: '',
  recipe_ingredients: '',
};

// Shared styles so every field matches the recipe display page
const fieldClass = "flex flex-col gap-1";
const labelClass = "text-xs font-bold text-[#183C04]/60";
const inputClass = "bg-white border border-[#EBE5D8] rounded-lg px-3 py-2";
const listClass = "flex flex-col divide-y divide-[#EBE5D8] mb-2 text-sm";
const clearClass = "self-end mt-1 text-sm font-semibold text-[#183C04]/60 hover:text-[#C1622D] cursor-pointer";

// Initial Recipe Form Values
type RecipeFormProps = {
    onSubmit: (values: RecipeFormValues) => void;
    initialValues?: Partial<RecipeFormValues>;
}

function RecipeForm({ onSubmit, initialValues }: RecipeFormProps) {
    const [form, setForm] = useState<RecipeFormValues>({...emptyRecipe, ...initialValues});
    const [formText, setFormText] = useState<FormText>(emptyFormText);
    const isUrlLocked = Boolean(initialValues?.source_url);
    const [hours, setHours] = useState<string>("");
    const [minutes, setMinutes] = useState<string>("");

    const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
        const { name, value } = e.target;

        if (name === 'recipe_ingredients' || name === 'instructions') {
            setFormText(prev => ({ ...prev, [name]: value}))
        }
        // Prev: latest version of form
        // ...prev -> copies every existing field/info into a new RecipeFormValues object
        // [name]:value -> key lookup? Name is the field changed, value is the text/well value
        else {
            setForm(prev => ({ ...prev, [name]: value }));
        }
    }

    const handleAddItem = (e: React.KeyboardEvent<HTMLTextAreaElement>, fieldname: 'instructions'|'recipe_ingredients') => {
        if (e.key === 'Enter') {
            e.preventDefault()
            if (!formText[fieldname].trim()){return}
            setForm(prev => ({ ...prev, [fieldname]: [...prev[fieldname], formText[fieldname]] }))
            setFormText(prev => ({ ...prev, [fieldname]: ''}))
        }
    }

    const handleEditItem = (fieldname: 'instructions' | 'recipe_ingredients', index: number, newValue: string) => {
        setForm(prev => ({...prev, [fieldname]: prev[fieldname].map((item, i) =>
            i === index ? newValue : item)
        }));
    };

    const handleDeleteItem = (fieldname: 'instructions' | 'recipe_ingredients', index: number) => {
        setForm(prev => ({...prev, [fieldname]: prev[fieldname].filter((_, i) => i !== index)
        }));
    };

    const handleTagsChanges = (selectedOptions: MultiValue<TagOption>) => {
        const selectedValues = selectedOptions ? selectedOptions.map(option => option.value) : [];
        setForm(prev => ({...prev, tags: selectedValues}))
    }

    const handlePaste = (e: React.ClipboardEvent<HTMLTextAreaElement>, fieldname: 'instructions'|'recipe_ingredients') => {
        e.preventDefault()
        const pastedText = e.clipboardData.getData('text');
        const lines = pastedText.split(/\r?\n/)
        const cleanLines = lines.map((step) =>
            step.replace(/[\u25A2□☐+-]+/g, '').trim()
        ).filter((step) => step !== '');
        setForm(prev => ({ ...prev, [fieldname]: [...prev[fieldname], ...cleanLines]}))
    }

    const handleSubmit = (e: React.SubmitEvent<HTMLFormElement>) => {
        e.preventDefault();
        const totalMinutes = (parseInt(hours, 10) || 0) * 60 + (parseInt(minutes, 10) || 0);
        onSubmit({
            ...form,
            total_time: String(totalMinutes),
        });
    }

    // Repopulate form when new extracted recipe data arrives
    useEffect(() => {
        if (initialValues) {
            const rawMinutes = Number(initialValues.total_time) || 0;
            setHours(rawMinutes >= 60 ? String(Math.floor(rawMinutes / 60)) : "");
            setMinutes(rawMinutes > 0 ? String(rawMinutes % 60) : "");

            setForm({
                ...emptyRecipe,
                ...initialValues,
                // Ensure array/string fields stay safe even if backend returns invalid inputs
                total_time: initialValues.total_time != null ? String(initialValues.total_time) : "",
                tags: Array.isArray(initialValues.tags) ? initialValues.tags : [],
                nutrients: Array.isArray(initialValues.nutrients) ? initialValues.nutrients : [],
                instructions: Array.isArray(initialValues.instructions) ? initialValues.instructions : [],
                recipe_ingredients: Array.isArray(initialValues.recipe_ingredients)
                    ? initialValues.recipe_ingredients
                    : [],
            });
        }
    }, [initialValues])

    return (
        <form onSubmit={handleSubmit}>
        <fieldset className="relative grid grid-cols-1 md:grid-cols-2 font-display text-[#183C04] gap-5 w-full max-w-3xl mx-auto p-6 bg-[#FFFDF7] border border-[#EBE5D8] rounded-2xl shadow-sm">
            <legend className="px-3 text-xl font-bold">Recipe Submission</legend>
            <div className={fieldClass}>
                <label className={labelClass}>Recipe Title:</label>
                <input type="text" name="title" onChange={handleChange} value={form.title} placeholder="Recipe Title" 
                    className={inputClass} required/>
            </div>
            <div className={fieldClass}>
                <label className={labelClass}>Recipe URL:</label>
                <input
                    type="text"
                    name="source_url"
                    onChange={handleChange}
                    value={form.source_url}
                    placeholder="Recipe URL"
                    disabled={isUrlLocked}
                    className={`${inputClass} ${
                        isUrlLocked ? "bg-gray-100 text-[#183C04]/50 cursor-not-allowed" : ""
                    }`}
                />
            </div>
            <div className={fieldClass}>
                <label className={labelClass}>Recipe Platform:</label>
                <select name="source_platform" value={form.source_platform} onChange={handleChange} 
                    className={`${inputClass} invalid:text-[#5b5b5b]`} required>
                    <option value={''} disabled>Select recipe platform</option>
                    <option value={"Instagram"}>Instagram</option>
                    <option value={"TikTok"}>TikTok</option>
                    <option value={"Webpage"}>Webpage</option>
                    <option value={"Personal Recipe"}>Personal Recipe</option>
                </select>
            </div>
            <div className={fieldClass}>
                <label className={labelClass}>Recipe Author:</label>
                <input type="text" name="created_by" onChange={handleChange} value={form.created_by} placeholder="Recipe Author" 
                    className={inputClass}/>
            </div>
            <div className={fieldClass}>
                <label className={labelClass}>Category:</label>
                <select name="category" value={form.category} onChange={handleChange} 
                    className={`${inputClass} invalid:text-[#5b5b5b]`} required>
                    <option value={''} disabled>Select recipe category</option>
                    <option value={"Breakfast"}>Breakfast</option>
                    <option value={"Lunch"}>Lunch</option>
                    <option value={"Dinner"}>Dinner</option>
                    <option value={"Dessert"}>Dessert</option>
                    <option value={"Main Course"}>Main Course</option>
                    <option value={"Snack"}>Snack</option>
                    <option value={"Other"}>Other</option>
                </select>
            </div>
            <div className={fieldClass}>
                <label className={labelClass}>Servings:</label>
                <input type="text" name="servings" onChange={handleChange} value={form.servings} placeholder="Servings" 
                    className={inputClass} required/>
            </div>
            <div className={fieldClass}>
                <label className={labelClass}>Overall Time:</label>
                <div className="flex gap-2">
                    <div className="relative flex items-center flex-1">
                        <input
                            type="number"
                            min="0"
                            value={hours}
                            onChange={(e) => setHours(e.target.value)}
                            placeholder="0"
                            className={`${inputClass} w-full pr-10`}
                        />
                        <span className="absolute right-3 text-sm font-medium text-[#183C04]/60 pointer-events-none">
                            hr
                        </span>
                    </div>
                    <div className="relative flex items-center flex-1">
                        <input
                            type="number"
                            min="0"
                            max="59"
                            value={minutes}
                            onChange={(e) => setMinutes(e.target.value)}
                            placeholder="0"
                            className={`${inputClass} w-full pr-12`}
                        />
                        <span className="absolute right-3 text-sm font-medium text-[#183C04]/60 pointer-events-none">
                            min
                        </span>
                    </div>
                </div>
            </div>
            <div className={fieldClass}>
                <label className={labelClass}>Recipe Image WIP (drop? upload?):</label>
                <input type="text" name="image_url" onChange={handleChange} value={form.image_url} placeholder="Recipe image" 
                    className={inputClass}/>
            </div>

            <div className={`${fieldClass} col-span-full`}>
                <label className={labelClass}>Recipe Tags</label>
                <Select isMulti name="tags" options={recipeTags} value={recipeTags.filter(option => form.tags.includes(option.value))}
                    onChange={handleTagsChanges} className="invalid:text-[#5b5b5b]"
                    styles={{ control: (base) => ({ ...base, borderColor: '#EBE5D8', borderRadius: 8 }) }}>
                </Select>
            </div>
            
            <div className={`${fieldClass} col-span-full`}>
                <label className={labelClass}>Recipe Description:</label>
                <textarea name="description" onChange={handleChange} value={form.description} rows={3} 
                    className={`${inputClass} resize-none`} placeholder="Recipe Description..."></textarea>
            </div>
            <div className={`${fieldClass} col-span-full`}>
                <label className={labelClass}>Recipe Steps:</label>

                {form.instructions.length > 0 && (
                    <ul className={listClass}>
                        {form.instructions.map((step, id) => (
                            <li key={id} className="flex gap-3 items-start py-2">
                                <p className="flex items-center justify-center shrink-0 w-6 h-6 mt-2 rounded-full bg-[#183C04] text-white font-bold text-xs">
                                    {id + 1}
                                </p>
                                <textarea
                                    rows={2}
                                    value={step}
                                    onChange={(e) => handleEditItem('instructions', id, e.target.value)}
                                    className={`${inputClass} flex-1 resize-none`}
                                />
                                <button
                                    type="button"
                                    onClick={() => handleDeleteItem('instructions', id)}
                                    className="mt-2 text-xs font-bold text-[#183C04]/50 hover:text-red-600 cursor-pointer px-2 py-1"
                                    aria-label="Remove step"
                                >
                                    ✕
                                </button>
                            </li>
                        ))}
                    </ul>
                )}
                <textarea 
                    name="instructions" 
                    rows={3} 
                    className={`${inputClass} resize-none`} 
                    placeholder="Add an instruction and press Enter..." 
                    onKeyDown={(e) => handleAddItem(e, 'instructions')}
                    value={formText.instructions} 
                    onChange={handleChange}
                    onPaste={(e) => handlePaste(e, 'instructions')}/>
                <input type="button" value="Clear" className={clearClass} onClick={() => setForm(prev => ({ ...prev, instructions: [] }))}/>
            </div>

            <div className={`${fieldClass} col-span-full`}>
                <label className={labelClass}>Recipe Ingredients:</label>
                {form.recipe_ingredients.length > 0 && (
                    <ul className={listClass}>
                        {form.recipe_ingredients.map((ing, id) => (
                            <li key={id} className="flex gap-3 items-center py-2">
                                <input
                                    type="text"
                                    value={ing}
                                    onChange={(e) => handleEditItem('recipe_ingredients', id, e.target.value)}
                                    className={`${inputClass} flex-1 font-semibold`}
                                />
                                <button
                                    type="button"
                                    onClick={() => handleDeleteItem('recipe_ingredients', id)}
                                    className="text-xs font-bold text-[#183C04]/50 hover:text-red-600 cursor-pointer px-2 py-1"
                                    aria-label="Remove ingredient"
                                >
                                    ✕
                                </button>
                            </li>
                        ))}
                    </ul>
                )}
                <textarea 
                    name="recipe_ingredients" 
                    rows={3} 
                    className={`${inputClass} resize-none`} 
                    placeholder="Add an ingredient and press Enter..." 
                    onKeyDown={(e) => handleAddItem(e, 'recipe_ingredients')}
                    value={formText.recipe_ingredients}
                    onChange={handleChange}
                    onPaste={(e) => handlePaste(e, 'recipe_ingredients')}/>
                <input type="button" value="Clear" className={clearClass} onClick={() => setForm(prev => ({ ...prev, recipe_ingredients:[] })) }/>
            </div>
            {/* submit button */}
            <input 
                type='submit' 
                name="submit" 
                value="Submit" 
                className="col-span-full justify-self-center bg-[#183C04] hover:bg-[#122e03] text-white font-medium text-sm rounded-full px-10 py-3 shadow-sm cursor-pointer"/>
        </fieldset>
        </form>
    )
}

export default RecipeForm