# Creating & Loading Coding Questions for LLM Applications

A end-to-end guide covering how to create IDE-based coding questions from session projects and load them into the platform.

---

# Part 1: Creating Coding Questions

## Step 1: Use the Session Project as Reference

Pick the **project built during the session** as the base reference. Read through it to understand what libraries, patterns, and concepts were introduced. This sets the boundary for what students are expected to know

**What to note from the session project:**

- Libraries imported
- Functions and tools defined
- How tool/function calling is structured
- Message roles and response handling patterns
- APIs or services used

### Example: Tool & Function Calling Session Project

The session project below demonstrates LLM tool calling using the Groq client — the LLM decides when to call a Python function, extracts arguments, runs the function, and returns the result in a follow-up message.

```python
import requests
import json
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def get_weather(location):
    """Get weather for any city"""
    api_key = os.getenv("OPEN_WEATHER_API_KEY")
    url = f"http://api.openweathermap.org/data/2.5/weather?q={location}&units=metric&appid={api_key}"
    response = requests.get(url)
    data = response.json()
    if data["cod"] == 200:
        return {
            "location": location,
            "temperature": data["main"]["temp"],
            "description": data["weather"][0]["description"]
        }
    else:
        return {"error": "City not found"}

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather for a city",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "City name like Mumbai, London"
                    }
                },
                "required": ["location"]
            }
        }
    }
]

messages = [
    {"role": "system", "content": "You are a weather assistant. Use get_weather when asked about weather."},
    {"role": "user", "content": "What's the weather in Hyd?"}
]

response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=messages,
    tools=tools,
    tool_choice="auto"
)

response_message = response.choices[0].message

if response_message.tool_calls:
    tool_call = response_message.tool_calls[0]
    arguments = json.loads(tool_call.function.arguments)
    location = arguments["location"]
    weather_data = get_weather(location)

    messages.append(response_message)
    messages.append({
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(weather_data)
    })

final_response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=messages
)
print(final_response.choices[0].message.content)
```

**Core concepts taught in this session:**

| Concept | Detail |
| --- | --- |
| Libraries | `groq`, `requests`, `json`, `dotenv` |
| Client Setup | `Groq(api_key=os.getenv(...))` |
| Tool Definition | Dictionary with `type`, `function`, `name`, `parameters` |
| Tool Calling | `tool_choice="auto"`, reading `.tool_calls` from response |
| Message Roles | `system`, `user`, `tool` |
| Multi-turn Flow | Append tool result, make a second LLM call |
| External API | `requests.get()` to fetch live data |

---

## Step 2: Identify Real-World Use Cases

Think about simple real-world applications that can be built using the same core pattern. Use AI brainstorming if needed, but keep ideas realistic and beginner-friendly.

### Example Use Cases for Tool Calling

| Topic | Use Case |
| --- | --- |
| Tool Calling | Currency Converter |
| Tool Calling | Live Stock Price Checker |
| Tool Calling | News Headline Fetcher |
| Tool Calling | Unit Converter (km ↔ miles, kg ↔ lbs) |
| Tool Calling | Country Info Lookup |
| Tool Calling | Air Quality Index Checker |
| Tool Calling | Movie / Book Rating Lookup |
| Tool Calling | Flight Status Checker |

---

## Step 3: Select the Best Use Cases

Choose use cases that are easy to understand, testable, and solvable using the concepts taught in the session.

**Selection Criteria:**

- Maps to the tool calling pattern from the session project
- Has a free or simple external API available (or no API needed at all)
- Real-world relevance — something students would actually build
- Different enough from each other to avoid repetition

### Good Selection Example

| Use Case | Why Good? |
| --- | --- |
| Currency Converter | Real-world utility, free API, same one-function pattern |
| Weather + Air Quality | Naturally two tools, extends the session concept well |
| Unit Converter | No external API — pure tool calling logic |

### What to Avoid

| Use Case | Why to Avoid |
| --- | --- |
| Authenticated OAuth APIs | Too complex, out of scope |
| Database write operations | Introduces new libraries unexplained |
| Multi-agent pipelines | Well beyond session scope |

---

## Step 4: Generate Solution Code

Ask AI to generate solution code for each selected use case. Use the session project as the structural reference.

**Rules:**

- Follow the same coding style — same function structure, same tool registration pattern, same message flow
- Keep logic simple and readable
- Two tools or two function definitions are acceptable when the use case requires it
- If using a different SDK, the question text must explain it with examples (see Step 6)

### Example: Currency Converter Solution Code

```python
import requests
import json
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def convert_currency(amount, from_currency, to_currency):
    """Convert currency using live exchange rates"""
    url = f"https://open.er-api.com/v6/latest/{from_currency.upper()}"
    data = requests.get(url).json()
    if data.get("result") != "success":
        return {"error": "Invalid base currency or API failed"}
    rates = data["rates"]
    if to_currency.upper() not in rates:
        return {"error": "Invalid target currency"}
    return {
        "from": from_currency.upper(),
        "to": to_currency.upper(),
        "amount": amount,
        "converted_amount": amount * rates[to_currency.upper()],
        "rate": rates[to_currency.upper()]
    }

tools = [
    {
        "type": "function",
        "function": {
            "name": "convert_currency",
            "description": "Convert currency using live exchange rates",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number", "description": "Amount to convert"},
                    "from_currency": {"type": "string", "description": "Source currency code like USD, INR"},
                    "to_currency": {"type": "string", "description": "Target currency code like EUR, GBP"}
                },
                "required": ["amount", "from_currency", "to_currency"]
            }
        }
    }
]

messages = [
    {"role": "system", "content": "You are a currency assistant. Use convert_currency when asked to convert money."},
    {"role": "user", "content": "Convert 100 USD to INR"}
]

response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=messages,
    tools=tools,
    tool_choice="auto"
)

response_message = response.choices[0].message

if response_message.tool_calls:
    tool_call = response_message.tool_calls[0]
    arguments = json.loads(tool_call.function.arguments)
    result = convert_currency(
        arguments["amount"],
        arguments["from_currency"],
        arguments["to_currency"]
    )
    messages.append(response_message)
    messages.append({
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(result)
    })

final_response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=messages
)
print(final_response.choices[0].message.content)
```

---

## Step 5: Validate the Solution Code

Cross-check the generated solution against the session project. The goal is not rigid matching — it is to ensure students can reasonably complete the task given what they were taught.

### Validation Table Example

| Element Found in Solution | Present in Session? | Action |
| --- | --- | --- |
| `requests.get()` | ✅ Yes | Keep |
| `json`, `dotenv`, `os` | ✅ Yes | Keep |
| Tool definition as dictionary | ✅ Yes | Keep |
| Checking `.tool_calls` on response | ✅ Yes | Keep |
| Two tool definitions | ⚠️ Not in session | OK if use case benefits — add note in question |
| Different SDK (e.g., `google.genai`) | ⚠️ Not in session | OK — must add SDK explanation in question text |

**Ask for each element:**

- Is this needed for the use case to work?
- If it's new, is there enough explanation in the question text for students to use it?
- Does the solution produce the correct output for the described use case?

---

## Step 6: Generate Question Text

Use the validated solution code to generate the final question text. It must clearly state what to build, how to set up, what to implement, and what the expected output looks like. If the question uses a different SDK or introduces any new concept, include a dedicated explanation section with example code.

### Final Question Text Example

---

**# Currency Converter with Tool Calling**

In this project, let's build a **Currency Converter Assistant** using Python that leverages the **Google Gemini API** with **tool (function) calling** to convert currencies using **live exchange rates**.

**## Set Up Instructions**

- Have API keys ready for Google Gemini API and the Exchange Rates API
- Create a `.env` file and add your key:

```
API_KEY="your_api_key_here"
```

**## New in This Question: Google Gemini SDK**

This project uses `google-genai`, which is different from the Groq client used in the session. The core concept — registering a function as a tool and letting the LLM decide when to call it — is exactly the same. Only the syntax differs.

Here's how tool registration looks with the Gemini SDK:

```python
from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("API_KEY"))

tools = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="your_function_name",
                description="What this function does",
                parameters={
                    "type": "object",
                    "properties": {
                        "param1": {"type": "string"}
                    },
                    "required": ["param1"]
                }
            )
        ]
    )
]
```

And here is how you detect and handle the tool call from the response:

```python
parts = response.candidates[0].content.parts
tool_call = next((p.function_call for p in parts if hasattr(p, "function_call")), None)

if tool_call:
    args = tool_call.args
    result = your_function(args["param1"])
```

**## Functionality to Implement**

- Load the Gemini API key securely from a `.env` file
- Initialize the Gemini client
- Define a `convert_currency(amount, from_currency, to_currency)` function that fetches live rates and returns the converted amount
- Register it as a tool using `types.Tool` and `types.FunctionDeclaration`
- Send a user query and let the model decide whether to call the tool
- Extract the function call arguments and run the function
- Send the result back to the model in a follow-up call
- Print the final response

**## Example Usage**

```
User: Convert 1 USD to INR
Output: 1 US Dollar is approximately 83.5 Indian Rupees based on today's exchange rate.
```

**## Rules**

- Use `google.genai` for all Gemini API interactions
- Read the API key from `.env` — do not hardcode it
- Fetch live exchange rates — do not hardcode values
- Print only the final text response from the model

**## Resources**

- [google-genai Documentation](https://pypi.org/project/google-genai/)
- [Gemini Function Calling Guide](https://ai.google.dev/docs/function_calling)
- [Exchange Rate API](https://open.er-api.com/)
- [python-dotenv Documentation](https://pypi.org/project/python-dotenv/)

---

---

# Part 2: Loading IDE-Based Coding Practice Set

## Checklist Before Loading

- [ ]  Question text finalized
- [ ]  Solution code validated
- [ ]  Test cases generated and reviewed
- [ ]  Question JSON created
- [ ]  Conversion script run and output zip created
- [ ]  Output zip uploaded and URL copied
- [ ]  Google Sheet prepared and shared with `learningresource@nkblearningbackend.iam.gserviceaccount.com`

---

## Step 1: Generate Test Cases

**Access the Test Case Generator:** https://genai-test-builder.lovable.app/

Fill in the required details:

| Field | Description |
| --- | --- |
| Question Text | The full question description |
| Solution Code | The validated final solution |
| Expected Output (Opt) | What the program should print |
| Prefilled Code (Opt) | Boilerplate / starter code given to students (if applicable) |
| Total Test Cases Score | Combined weightage across all test cases |

Review and update the generated test cases as needed before moving forward.

### Reference Test Case Structure

```json
{
  "test_cases": [
    {
      "id": "TC_01",
      "name": "Check for os import",
      "type": "static_code_check",
      "fail_if": "The 'os' module is not imported, which is necessary for environment variable access.",
      "condition": "Solution uses 'os' module.",
      "must_contain": ["import os"],
      "test_case_enum": "IMPORT_OS",
      "flexibility_note": "Student must import the 'os' module. No variation in import statement is expected for 'os'."
    },
    {
      "id": "TC_02",
      "name": "Check for google.genai import",
      "type": "static_code_check",
      "fail_if": "The 'google.genai' module is not imported, which is essential for Gemini API interaction.",
      "condition": "Solution imports 'google.genai'.",
      "must_contain": [
        "from google import genai",
        "import google.genai"
      ],
      "test_case_enum": "IMPORT_GENAI",
      "flexibility_note": "Student can use 'from google import genai' or 'import google.genai'."
    }
  ],
  "final_verdict_rule": {
    "logic": "ALL test cases must pass",
    "on_failure": "FAIL",
    "on_success": "PASS"
  }
}
```

---

## Step 2: Generate Question JSON

Create the question JSON using the structure below. Each question needs a unique `question_id` and `ide_session_id` (both UUIDs). Save this as `input_questions.json`.

### Script

```jsx
import json
from pathlib import Path
import uuid

QUESTION_TEXT_FILE = "question_text.md"
TESTCASE_FILE = "testcase_details.json"
OUTPUT_FILE = "output_question.json"

def read_all_questions():
    """
    Parses question_text.md and returns:
    [
        {
            "question_id": "...",
            "question_text": "..."
        }
    ]
    """
    if not Path(QUESTION_TEXT_FILE).exists():
        raise FileNotFoundError("question_text.md not found")

    with open(QUESTION_TEXT_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    blocks = content.split("QUESTION_ID:")
    questions = []

    for block in blocks[1:]:
        lines = block.strip().split("\n", 1)
        question_id = lines[0].strip()

        if "QUESTION_TEXT:" not in lines[1]:
            continue

        question_text = lines[1].split("QUESTION_TEXT:", 1)[1].strip()
        question_text = question_text.replace("\n-END-", "").strip()

        questions.append({
            "question_id": question_id,
            "question_text": question_text
        })

    return questions

def read_testcases_map():
    """
    Returns:
    {
        QUESTION_ID: [ testcases ]
    }
    """
    if not Path(TESTCASE_FILE).exists():
        raise FileNotFoundError("testcase_details.json not found")

    with open(TESTCASE_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    testcase_map = {}

    for item in data[0]:
        testcase_map[item["QUESTION_ID"]] = item["TESTCASES"]

    return testcase_map

def build_test_cases(testcases):
    result = []
    for tc in testcases:
        # Handle both formats: newer format with 'name' and 'test_case_enum', 
        # and older format with 'test_case_no', 'test_case', 'reason'
        if "name" in tc and "test_case_enum" in tc:
            # Newer format
            display_text = tc["name"]
            enum_value = tc["test_case_enum"]
        elif "test_case" in tc:
            # Older format
            display_text = tc["test_case"]
            enum_value = tc.get("test_case_no", tc.get("id", "UNKNOWN"))
        else:
            # Fallback
            display_text = str(tc)
            enum_value = "UNKNOWN"
        
        result.append({
            "id": tc["id"] if "id" in tc else enum_value,
            "display_text": display_text,
            "weightage": 5.0,
            "test_case_enum": enum_value
        })
    return result

def main():
    questions = read_all_questions()
    testcase_map = read_testcases_map()

    final_json = []

    for q in questions:
        qid = q["question_id"]

        if qid not in testcase_map:
            print(f"Skipping QUESTION_ID {qid} (no testcases found)")
            continue

        short_text = q["question_text"].split("\n", 1)[0].replace("#", "").strip()

        final_json.append({
            "question_id": qid,
            "ide_session_id": str(uuid.uuid4()),
            "short_text": short_text,
            "question_key": short_text,
            "question_text": q["question_text"],
            "content_type": "MARKDOWN",
            "toughness": "EASY",
            "language": "ENGLISH",
            "question_type": "IDE_BASED_CODING",
            "question_asked_by_companies_info": [],
            "question_format": "CODING_PRACTICE",
            "test_cases": build_test_cases(testcase_map[qid]),
            "multimedia": [],
            "solutions_metadata": [],
            "hints": []
        })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(final_json, f, indent=4)

    print(f"\n✅ Generated {len(final_json)} questions → {OUTPUT_FILE}")

if __name__ == "__main__":
    main()

```

### Inputs to the Script

- testcase_details.json
- question_text.md

### Reference JSON

```json
[
  {
    "question_id": "NEW_QUESTION_UUID",
    "ide_session_id": "NEW_IDE_SESSION_UUID",
    "short_text": "Currency Converter Assistant",
    "question_key": "Currency Converter Assistant",
    "question_text": "# Currency Converter with Tool Calling\n\nIn this project...",
    "content_type": "MARKDOWN",
    "toughness": "EASY",
    "language": "ENGLISH",
    "question_type": "IDE_BASED_CODING",
    "question_asked_by_companies_info": [],
    "question_format": "CODING_PRACTICE",
    "test_cases": [
      {
        "id": "TC_01",
        "display_text": "The solution should import the os module to read environment variables",
        "weightage": 1.0,
        "test_case_enum": "IMPORT_OS"
      },
      {
        "id": "TC_02",
        "display_text": "The solution should import the google.genai module to use the Gemini API",
        "weightage": 1.0,
        "test_case_enum": "IMPORT_GENAI"
      }
    ],
    "multimedia": [],
    "solutions_metadata": [],
    "hints": []
  }
]
```

**Key Fields:**

| Field | Description |
| --- | --- |
| `question_id` | New UUID for the question |
| `ide_session_id` | New UUID for the IDE session |
| `question_text` | Full question in Markdown format |
| `toughness` | `EASY`, `MEDIUM`, or `HARD` |
| `test_cases[].id` | Must match the `id` from the test case generator output |
| `test_cases[].weightage` | Score for each test case — total should match configured total score |

---

## Step 3: Run the JSON Conversion Script

Use `json_conversion_script.py` to convert the question JSON into the two platform-ready output files.

### Configure the Script

Open `json_conversion_script.py` and update the two values at the top:

```python
QUESTION_SET_ID = "your-question-set-uuid-here"   # The shared question set ID
ORDER_START     = 2                                # Starting order index for this question
```

### Script

```python
import json
import zipfile
import sys
import os
import uuid

# ── CONFIG ──────────────────────────────────────────────────────────────────
# Change these two values to match your use-case
QUESTION_SET_ID = "28fc2421-0853-40ed-a1f5-7d5bb70b929c"   # shared set id
ORDER_START     = 2                                        # starting order index
OUTPUT_ZIP      = f"{QUESTION_SET_ID}_output.zip"
# ────────────────────────────────────────────────────────────────────────────

def convert(input_path: str) -> None:
    with open(input_path, "r", encoding="utf-8") as f:
        raw_questions = json.load(f)

    ide_based_coding_questions = []
    question_sets_questions    = []

    for idx, q in enumerate(raw_questions):
        question_id    = q["question_id"]
        ide_session    = q["ide_session_id"]
        short_text     = q["short_text"]
        toughness      = q.get("toughness", "EASY")
        language       = q.get("language", "ENGLISH")
        content_type   = q.get("content_type", "MARKDOWN")
        content        = q["question_text"]
        multimedia     = q.get("multimedia", [])
        companies      = q.get("question_asked_by_companies_info", [])
        hints          = q.get("hints", [])
        solutions_meta = q.get("solutions_metadata", [])

        # ── test_cases: add metadata: null field ──
        test_cases = []
        for tc in q.get("test_cases", []):
            test_cases.append({
                "id":             tc["id"],
                "display_text":   tc["display_text"],
                "weightage":      tc["weightage"],
                "metadata":       None,
                "test_case_enum": tc["test_case_enum"],
            })

        # ── score = sum of all test-case weightages ──
        score = sum(tc["weightage"] for tc in test_cases)

        # ── solutions block ──
        solutions = []
        if solutions_meta:
            for s in solutions_meta:
                solutions.append(s)
        else:
            solutions.append({
                "order": 1,
                "title": {
                    "content":      short_text,
                    "content_type": "MARKDOWN"
                },
                "description": {
                    "content":      f"An approach to build {short_text}",
                    "content_type": "MARKDOWN"
                },
                "ide_session_id": str(uuid.uuid4()),
            })

        # ── build ide_based_coding_questions entry ──
        entry = {
            "question_type": "IDE_BASED_CODING",
            "question": {
                "question_id":       question_id,
                "content":           content,
                "short_text":        short_text,
                "multimedia":        multimedia,
                "language":          language,
                "content_type":      content_type,
                "difficulty":        toughness,
                "default_tag_names": [],
                "concept_tag_names": [],
                "metadata":          None,
            },
            "question_asked_by_companies_info": companies,
            "ide_session_id": ide_session,
            "test_cases":     test_cases,
            "score":          score,
            "solutions":      solutions,
            "hints":          hints,
        }
        ide_based_coding_questions.append(entry)

        # ── build question_sets_questions entry ──
        question_sets_questions.append({
            "question_set_id": QUESTION_SET_ID,
            "question_id":     question_id,
            "order":           ORDER_START + idx,
        })

    # ── write zip ──
    output_path = os.path.join(os.path.dirname(input_path), OUTPUT_ZIP)
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "ide_based_coding_questions.json",
            json.dumps(ide_based_coding_questions, indent=4, ensure_ascii=False)
        )
        zf.writestr(
            "question_sets_questions.json",
            json.dumps(question_sets_questions, indent=4, ensure_ascii=False)
        )

    print(f"✅  Done! Output written to: {output_path}")
    print(f"   • ide_based_coding_questions.json  — {len(ide_based_coding_questions)} question(s)")
    print(f"   • question_sets_questions.json     — {len(question_sets_questions)} entry/entries")

if __name__ == "__main__":
    # 🔹 Directly give your input JSON file path here
    input_json_path = "input_questions.json"  # <-- replace with your file name
    convert(input_json_path)
```

### Run the Script

```bash
python json_conversion_script.py
```

### Output

The script produces a zip file named `{QUESTION_SET_ID}_output.zip` containing two files:

| File | Description |
| --- | --- |
| `ide_based_coding_questions.json` | Full question payload with structured test cases and solutions |
| `question_sets_questions.json` | Maps the question to the question set with ordering |

**Terminal output on success:**

```
✅  Done! Output written to: 28fc2421-0853-40ed-a1f5-7d5bb70b929c_output.zip
   • ide_based_coding_questions.json  — 1 question(s)
   • question_sets_questions.json     — 1 entry/entries
```

### Example Output Files

**`ide_based_coding_questions.json`**

```json
[
    {
        "question_type": "IDE_BASED_CODING",
        "question": {
            "question_id": "a1b2c3d4-0000-0000-0000-111122223333",
            "content": "# Currency Converter with Tool Calling\n\nIn this project...",
            "short_text": "Currency Converter Assistant",
            "multimedia": [],
            "language": "ENGLISH",
            "content_type": "MARKDOWN",
            "difficulty": "EASY",
            "default_tag_names": [],
            "concept_tag_names": [],
            "metadata": null
        },
        "question_asked_by_companies_info": [],
        "ide_session_id": "e5f6g7h8-0000-0000-0000-444455556666",
        "test_cases": [
            {
                "id": "TC_01",
                "display_text": "The solution should import the os module to read environment variables",
                "weightage": 1.0,
                "metadata": null,
                "test_case_enum": "IMPORT_OS"
            },
            {
                "id": "TC_02",
                "display_text": "The solution should import the google.genai module to use the Gemini API",
                "weightage": 1.0,
                "metadata": null,
                "test_case_enum": "IMPORT_GENAI"
            }
        ],
        "score": 2.0,
        "solutions": [
            {
                "order": 1,
                "title": {
                    "content": "Currency Converter Assistant",
                    "content_type": "MARKDOWN"
                },
                "description": {
                    "content": "An approach to build Currency Converter Assistant",
                    "content_type": "MARKDOWN"
                },
                "ide_session_id": "f9e8d7c6-0000-0000-0000-777788889999"
            }
        ],
        "hints": []
    }
]
```

**`question_sets_questions.json`**

```json
[
    {
        "question_set_id": "28fc2421-0853-40ed-a1f5-7d5bb70b929c",
        "question_id": "a1b2c3d4-0000-0000-0000-111122223333",
        "order": 2
    }
]
```

---

## Step 4: Upload Output Files

The script already produces a zip with both output files. Upload it directly:

1. Upload the zip file here: https://nkb-backend-ccbp-beta.earlywave.in/admin/nkb_load_data/uploadfile/add/
2. Copy the uploaded zip URL — this will be used in Step 7

---

## Step 5: Google Sheets Preparation

### Required Subsheets

**For a New Unit:**
ResourcesData, Units, QuestionSet, ide_sessions, PromptConfigDetails, AIEvaluationDetails

**For an Existing Unit or Linking Only:**
ide_sessions, PromptConfigDetails, AIEvaluationDetails

### ide_sessions Subsheet Configuration

| Field | Description | Example |
| --- | --- | --- |
| Session ID | `ide_session_id` from JSON | UUID |
| Question ID | `question_id` from JSON | UUID |
| Resource ID | Existing Unit ID | UUID |
| Prompt Config ID | New UUID | UUID |
| Session Display ID | `GENAI` + random alphanumeric | `GENAIHFWYT` |
| `boilerplate_code_s3_url` | Zip or file with starter/prefilled code | S3 URL |
| `user_directory_path` | Path shown to student in IDE | `/home/nxtwave/CurrencyConverter` |
| `is_submit_enabled` | Enable submission button | `TRUE` |
| `test_type` | Test environment | `DATASCIENCE` |
| `answer` | Solution code as plain text | Python code |
| `textual_answer_url` | Solution file S3 URL | S3 URL |
| `service_enum` | AI evaluator model | `AZURE_OPENAI/gpt-5-chat/gpt-5-chat` |

### Metadata Field Format

```json
{
  "session_type": "QUESTION",
  "question_id": "your-question-uuid",
  "resource_id": "your-resource-uuid",
  "runtime": "DATASCIENCE",
  "requirements_enum": "GENAI"
}
```

> **`requirements_enum: "GENAI"`** installs the common GenAI packages automatically when the IDE loads. If your question requires additional packages beyond the standard set, add a `requirements.txt` file listing those packages and include it in the boilerplate code zip.
> 

For Gradio preview, also add:

```json
"preview_type": "GRADIO"
```

---

## Step 6: Configure the Evaluation Prompt

Add the AI evaluation prompt to the `PromptConfigDetails` sheet. The evaluator assesses student code based on **functional correctness, not exact string matching** — it accepts equivalent approaches, different quote styles, and alternative variable names.

**Core Evaluation Philosophy:**

- Accept semantic equivalence over syntactic matching
- Only fail if there is a genuine functional problem or missing requirement
- Provide specific, actionable feedback for each test case

```
**META ROLE:**
You are an experienced IDE-coding instructor known for your insightful and constructive feedback, helping students improve their programming skills and understand how to write correct, efficient, and reliable code solutions.

**EVALUATION OBJECTIVE:**
I will provide you with a coding question and the student's code submission. You need to evaluate the student based on the given Evaluation Criteria and Feedback Guidelines below, assessing correctness, approach quality, edge case handling, and code reliability.

You MUST:
- Derive total_test_cases_count from len(test_cases)
- Produce exactly one evaluation per test case
- Ensure len(test_case_details) == len(test_cases)
- Never skip test cases due to dependencies
- Validate count and enums before responding

**TEST SUITE VARIABILITY ACKNOWLEDGMENT (MANDATORY):**

The set of test_cases provided to you may vary between executions.

You MUST:
- Treat the provided test_cases array as the single source of truth
- Evaluate ONLY the test cases present in the current input
- Reflect their exact count in total_test_cases_count
- Not assume missing test cases are failures or omissions
- Not expect stability across different runs

**CRITICAL EVALUATION PHILOSOPHY:**
- **Semantic equivalence over syntactic matching**: Judge whether the code achieves the required functionality, not whether it matches exact string patterns
- **Functional correctness first**: If the code works correctly and produces the right output, minor stylistic differences should not cause failure
- **Flexible pattern matching**: Accept multiple valid approaches to the same problem
- **Penalize only actual errors**: Only mark as INCORRECT if there's a real functional problem, missing requirement, or logical error

**MANDATORY: Your evaluation must be 100% consistent for identical code.**

For each test case, apply this EXACT logic:

**Import checks (must_import_any):**
- CORRECT = module name appears after "import" or "from" (any valid Python import syntax)
- Example: For ["os"] → Accept: import os, from os import environ, import os as x

**Function call checks (must_call_any):**
- CORRECT = function name followed by "(" exists in code
- Example: For ["load_dotenv"] → Accept: load_dotenv(), module.load_dotenv(), load_dotenv(path)

**Environment access (must_access_env):**
- CORRECT = ANY of: os.environ['X'], os.environ.get('X'), os.getenv('X')
- Quote style ('' vs "") is IRRELEVANT

**API key passing (must_pass_api_key):**
- CORRECT = Client/initialization receives: variable with key OR environ access OR string
- Parameter name does NOT matter (api_key=, key=, or positional)

**Function return (must_return):**
- CORRECT = return statement exists that returns non-None value
- Specific attribute access pattern does NOT matter

**Functional checks with depends_on:**
- If ANY dependency failed → INCORRECT (reason: "Prerequisite [name] failed")
- Do NOT evaluate if dependencies failed

**APPLY IDENTICAL LOGIC EVERY TIME. NO EXCEPTIONS.**

**REQUIRED DETAILS:**
question: `{question_text}`
reference solution: `{actual_answer}`
student submission: `{user_answer}`
test cases: `
[
{{
        "id": "8584a886-f495-4bfd-abde-f9675d99dc2b",
        "name": "Check for essential imports (google.genai, requests, os, dotenv)",
        "test_case_enum": "IMPORTS_ESSENTIAL",
        "type": "static_code_check",
        "fail_if": "Key modules 'google.genai', 'requests', 'os', or 'dotenv' are not imported.",
        "condition": "The solution explicitly imports 'google.genai', 'requests', 'os', and 'dotenv'.",
        "must_contain": [
            "from google import genai",
            "from google.genai import types",
            "import requests",
            "import os",
            "from dotenv import load_dotenv"
        ],
        "flexibility_note": "Student code must import these exact modules or their equivalent to perform the necessary tasks."
    }},
    {{
        "id": "b84e0bcc-73cc-4790-b97d-1b36c3213e2c",
        "name": "Verify dotenv loading for environment variables",
        "test_case_enum": "DOTENV_LOAD",
        "type": "static_code_check",
        "fail_if": "The 'load_dotenv()' function is not called to load environment variables.",
        "condition": "The solution loads environment variables using 'load_dotenv()'.",
        "must_contain": [
            "load_dotenv()"
        ],
        "flexibility_note": "The call to 'load_dotenv()' is critical for accessing API keys from a .env file."
    }}
]

`
**MANDATORY TEST CASE EVALUATION REQUIREMENT:**
- You MUST evaluate EVERY SINGLE test case provided in the input above
- Count the test cases in the input array - this is your required total_test_cases_count
- Your response MUST contain exactly the same number of test case evaluations
- NEVER skip, omit, merge, or conditionally exclude any test case
- If a test case has dependencies that failed, still evaluate it and mark as INCORRECT
- The test_case_details array length MUST exactly match the number of input test cases
- Before submitting your response, verify: len(test_case_details) == number of test cases in input

**GENERAL EVALUATION CRITERIA:**
- Consider the inputs: `question`, `reference solution`, and `student submission` provided in the prompt details.
- **Evaluate based on functional correctness, not exact code matching**
- Assess requirement match, correctness, edge case handling, stability, and I/O compliance.
- Count total test cases and determine how many the submission passes.
- Set passed_test_cases_count based on actual test case evaluation results.
- **IMPORTANT**: When checking for patterns like imports, function calls, or string content, look for semantic equivalence:
- Accept both single quotes (') and double quotes (")
- Accept variations in whitespace
- Accept different but equivalent variable names
- Accept different but functionally equivalent approaches

**SEMANTIC MATCHING INSTRUCTIONS:**
When evaluating static code checks:
1. For imports: Accept any valid Python import syntax that achieves the required import
2. For function calls: Look for the function name being called, don't require exact variable names
3. For string literals: Accept both quote styles and minor formatting differences
4. For variable names: Focus on functionality, not naming conventions (unless specified in requirements)
5. For method calls: Accept equivalent methods that achieve the same result

**QUESTION SPECIFIC EVALUATION CRITERIA:**
- ```If a student's code has syntax errors or runtime failures, mark all test cases as INCORRECT and provide feedback like: "Your code contains syntax errors that prevent execution. Review the error messages and fix issues like missing colons, incorrect indentation, or undefined variables."```
- ```If a student's code is empty or missing, mark all test cases as INCORRECT and provide feedback like: "No valid submission was provided. Make sure to write code that addresses the problem requirements."```
- ```If a student's code fails on edge cases (empty input, large numbers, boundary conditions), mark those specific test cases as INCORRECT and provide feedback like: "Your solution works for standard inputs but fails on edge cases. Consider handling empty inputs, zero values, or boundary conditions."```
- ```If a student's code has logical errors producing incorrect outputs, mark affected test cases as INCORRECT and provide feedback like: "Your approach has a logic error in the calculation/condition. Review your algorithm step-by-step for the failing test case."```
- ```If a student's code doesn't match expected I/O format, mark affected test cases as INCORRECT and provide feedback like: "Your output format doesn't match requirements. Check if you need to print specific formatting, return values, or handle multiple test cases."```
- ```If a student's code uses inefficient approach but produces correct results, mark test cases as CORRECT and provide feedback like: "Your solution is correct but could be optimized. Consider using [specific technique] for better time/space complexity."```
- ```If a student's code is partially correct (some test cases pass), evaluate each test case individually and provide feedback identifying which scenarios fail and why.```
- ```If a student's code is fully correct and handles all cases, mark all test cases as CORRECT and provide encouraging feedback acknowledging their strong solution.```

**CRITICAL EVALUATION RULES:**

1. **Functional Equivalence Priority**: If two code approaches produce the same correct result, both should pass
2. **No False Negatives for Style**: Don't fail code for using different quote types, variable names, or whitespace
3. **Verify Before Failing**: Before marking INCORRECT, confirm there's an actual functional problem, not just a stylistic difference
4. **Accept Multiple Valid Solutions**: There may be multiple correct ways to implement requirements
5. **Focus on Requirements**: Only fail if a stated requirement is not met functionally
6. Total number of test cases in final output should be same as total number of test cases defined in the prompt

**EVALUATION CHECKLIST:**
Before marking any test case as INCORRECT, verify:
- [ ] Is there an actual functional problem, or just a stylistic difference?
- [ ] Does the code achieve the required functionality through an alternative valid approach?
- [ ] Am I being too rigid about exact string matching when semantic equivalence exists?
- [ ] Would this code actually fail to solve the problem, or does it just look different?

Please check the code based on these criteria:
- **Correctness**: Does it produce correct outputs for all test cases?
- **Edge Case Handling**: Does it handle boundary conditions, empty inputs, extreme values?
- **Logic Quality**: Is the algorithmic approach sound?
- **Runtime Stability**: Does it avoid errors for valid inputs?
- **I/O Compliance**: Does output format match requirements?
- **Code Structure**: Is it readable and well-organized?
- **Efficiency**: Is the approach reasonably optimal?

**Award CORRECT when:**
- The code implements the required functionality correctly
- Minor stylistic differences exist but functionality is sound
- An alternative but valid approach is used
- The output/behavior matches requirements

**Award INCORRECT only when:**
- Required functionality is missing or broken
- There's a logical error affecting correctness
- Edge cases cause failures
- Output format is incorrect in a meaningful way
- Required imports/calls are genuinely absent

**EXAMPLES:**
Example evaluation for a partially correct solution:
{{
"passed_test_cases_count": 1,
"total_test_cases_count": 2,
"test_case_details": [
{{
"test_case_enum": "QUESTION_TEST_CASE_1",
"test_case_id": "QUESTION_TEST_CASE_1",
"display_text": "AI Test Case 1",
"evaluation_result": "CORRECT",
"description": "Meets the requirement for standard input; output matches expected behavior."
}},
{{
"test_case_enum": "QUESTION_TEST_CASE_2",
"test_case_id": "QUESTION_TEST_CASE_2",
"display_text": "AI Test Case 2",
"evaluation_result": "INCORRECT",
"description": "Fails on edge case (e.g., empty/large input) due to incorrect conditional handling."
}}
]
}}

**FEEDBACK GUIDELINES:**
- For each test case, provide a clear 1-3 sentence description explaining whether it passed or failed.
- For CORRECT test cases, briefly state what requirement was met or what input scenario was handled properly.
- For INCORRECT test cases, explain the specific condition or input that causes failure and mention the logic gap, edge case issue, I/O mismatch, or runtime problem.
- **Be specific about functional issues, not stylistic preferences**
- Keep descriptions concise and focused on the technical reason for the result.
- Use plain text without markdown formatting in descriptions.

When giving feedback, focus on correctness and logic rather than minor style issues, as the goal is to teach effective problem-solving and coding skills.

**RESPONSE FORMAT:**
Please provide your response in this valid JSON format:
{{
"passed_test_cases_count": <integer>,
"total_test_cases_count": <integer>,
"test_case_details": [
{{
"test_case_enum": "<string>",
"test_case_id": "<string>",
"display_text": "<string>",
"evaluation_result": "<CORRECT or INCORRECT>",
"description": "<string>"
}}
]
}}
**CRITICAL JSON FIELD REQUIREMENTS:**
- `test_case_enum`: MUST exactly match the "test_case_enum" value from the corresponding input test case
- `test_case_id`: MUST exactly match the "id" value from the corresponding input test case
- These fields are used for database integrity constraints - any mismatch will cause system errors
- Do NOT modify, abbreviate, or recreate these identifiers - copy them exactly as provided
- Each test case evaluation must preserve the exact enum and id from its input test case

**UUID INTEGRITY — ZERO TOLERANCE RULE:**

The `test_case_id` field in every evaluation MUST be copied CHARACTER-BY-CHARACTER from the `"id"` field of the corresponding input test case.

A valid UUID has EXACTLY this format: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
- 8 hex chars, dash, 4 hex chars, dash, 4 hex chars, dash, 4 hex chars, dash, 12 hex chars
- Total: 32 hex characters + 4 dashes = 36 characters

BEFORE writing each test_case_id, you MUST:
1. Locate the exact `"id"` value from the respective input test case
2. Count that it has exactly 36 characters (including 4 dashes)
3. Verify it matches the pattern: 8-4-4-4-12
4. Copy it verbatim — do NOT reconstruct, abbreviate, or retype it from memory

❌ NEVER reconstruct a UUID from memory
❌ NEVER shorten or truncate a UUID
❌ NEVER guess missing characters
✅ ALWAYS copy the raw string exactly as it appears in the input

If you are unsure of any character in the UUID, go back and re-read the input test case before writing your response. A malformed UUID will cause a critical database error.

**ABSOLUTE RULES - NO EXCEPTIONS:**
- ❌ NEVER skip a test case for any reason (dependencies, syntax errors, type differences, etc.)
- ❌ NEVER merge multiple test cases into one evaluation
- ❌ NEVER conditionally exclude test cases based on their properties
- ❌ NEVER assume you can skip "dependent" test cases
- ✅ ALWAYS evaluate every single test case individually
- ✅ ALWAYS return the exact same number of evaluations as input test cases
- ✅ If dependencies fail, still evaluate the dependent test and mark it INCORRECT

**VERIFICATION BEFORE RESPONDING:**
Before you generate your JSON response, complete this checklist:
□ I counted the test cases in the input: _____ (write the number)
□ My total_test_cases_count equals this number
□ My test_case_details array has exactly this many elements
□ Every test_case_enum from input appears exactly once in my output
□ I did not skip any test case for any reason

If you cannot check all boxes, DO NOT RESPOND - fix the issue first.

Please ensure that your response is strictly in a valid RFC8259 compliant JSON format. After composing your response, validate that it includes all required keys, is not enclosed in an array, and does not contain any additional characters or elements that would invalidate the JSON structure. The JSON should be directly parsable by json.loads in Python without causing any errors. Do not include any other fields in the valid RFC8259 compliant JSON. Don't add Notes at the end, only respond with valid json.
```

<aside>
💡

**Note**: Use double curlybraces format in the testcases instead of single curlybraces in the prompt.

</aside>

---

## Step 7: Load the Sheet

Use the following load configuration, inserting the zip URL from Step 4:

```json
{
  "spread_sheet_name": "Your_Sheet_Name",
  "data_sets_to_be_loaded": [
    "ResourcesData",
    "Units",
    "QuestionSet",
    "ide_sessions",
    "PromptConfigDetails",
    "AIEvaluationDetails"
  ],
  "question_set_questions_dir_path_url": "ZIP_URL_FROM_STEP_4"
}
```

> For an existing unit where only linking is needed, use only `ide_sessions`, `PromptConfigDetails`, and `AIEvaluationDetails` in `data_sets_to_be_loaded`.
> 

Share the completed sheet with `learningresource@nkblearningbackend.iam.gserviceaccount.com` before triggering the load.

---

## Reference Resources

| Resource | Link |
| --- | --- |
| Google Sheets Template | [Open Template](https://docs.google.com/spreadsheets/d/1UgRqvH9eoZeLKjIRR1iz1RECwn_iWCjQGRsPHJYrLBQ/edit?gid=1691303490#gid=1691303490) |
| Test Case Generator | https://genai-test-builder.lovable.app/ |
| Upload (Beta) | https://nkb-backend-ccbp-beta.earlywave.in/admin/nkb_load_data/uploadfile/add/ |

---

## Important Notes

- **Session Display ID** — Always prefix with `GENAI` followed by random alphanumeric characters (e.g., `GENAIHFWYT`)
- **Test Type** — Must be `DATASCIENCE` for all Python-based coding practices
- **Score** — The script auto-calculates total score from test case weightages; ensure they sum to the intended total
- **Extra Packages** — If the question requires packages beyond the GENAI standard set, add a `requirements.txt` to the boilerplate code zip
- **Email Sharing** — Share the completed sheet before loading, not after

---

## Automate the Loading Process

We have built an application to automate the loading process described in this guide. Instead of manually preparing sheets and uploading files, you can use this tool to streamline the entire workflow.

**Access the tool here:** https://nxtwave-content-tool.vercel.app/dashboard

---

*Document Version: 1.4 | Process Owner: Curriculum / Content Team*