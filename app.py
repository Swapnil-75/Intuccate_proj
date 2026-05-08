import os
import asyncio
from flask import Flask, request, jsonify, render_template 
from motor.motor_asyncio import AsyncIOMotorClient
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# --- Database & AI Helpers ---
def get_db():
    client = AsyncIOMotorClient(os.getenv("MONGO_URI"))
    return client["ai_project"]

def get_ai():
    return AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def process_logic(user_input, template, index=0):
    
    await asyncio.sleep(index * 1.0)
    
    final_prompt = f"{template} Answer briefly: {user_input}"
    ai_client = get_ai()
    
    try:
        response = await ai_client.chat.completions.create(
            model="gpt-4.1-nano",
            messages=[{"role": "user", "content": final_prompt}],
            max_tokens=60
        )
        ai_answer = response.choices[0].message.content.strip()
    except Exception as e:
        ai_answer = f"OpenAI Error: {str(e)}"
    
    db = get_db()
    await db.history.insert_one({
        "request": user_input,
        "response": ai_answer
    })
    return ai_answer

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ask-bulk', methods=['POST'])
async def ask_bulk():
    data = request.json
    inputs = data.get("userInput")
    
    if not inputs or not isinstance(inputs, list):
        return jsonify({"error": "Provide a list of strings in 'userInput'"}), 400

    db = get_db()
    prompt_doc = await db.prompts.find_one({"_id": "Education_Prompt"})
    if not prompt_doc:
        return jsonify({"error": "Prompt template not found in database"}), 500
        
    template = prompt_doc['template']

    tasks = [process_logic(text, template, i) for i, text in enumerate(inputs)]
    results = await asyncio.gather(*tasks)

    return jsonify({"responses": results})

if __name__ == '__main__':
    app.run(debug=True, threaded=False)