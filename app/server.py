from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from langserve import add_routes
from langchain.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama
import uvicorn
from app.rag import get_chain

app = FastAPI()


@app.get("/")
async def redirect_root_to_docs():
    return RedirectResponse("/rules/playground")


# Initialize the LLM and prompt
llm = ChatOllama(model='llama3.1' , temperature=0.3)
# Email checker endpoint
emailCheckerprompt = ChatPromptTemplate.from_messages(
    [
        ("system", "you are a highly intelligent AI model who does exactly what the prompt says"),
        (
            "system",
            """Given this email body:" {EmailBody} " ,I want you to check for multiple things that I will tell you now , 
        in the end I want you to output to me a big json ,
        where every key is the name of the check that I will give you.every check will have it own json which will have 3 keys,
        first key is "result" for the result of that check must be true/false , 
        the second key should be called "english_justification" which is a list separated by new lines of why you based your decision on that written in english ,
        the third key should be called "arabic_justification" which is a list separated by new lines of why you based your decision on that written in arabic.
        The checks are:
        1."grammatical_error" : Does this email contain grammatical errors?
        2."callToAction" : check if the email body has unexpected or unusual calls to action (e.g., immediate account verification, urgent payment). If it has , "result" should be true.
        3."confidentialInfo" : check if the email body has any direct requests for personal, financial, or sensitive information.If it has , "result" should be true.
        4."notPersonalized": check If the following email body has lack of personalization or absence of personal details that should be known to the sender.If it does , "result" should be true.
        5."phishingPhrases" : check If the email body has phishing phrases like "verify your account", "update your information", "your account has been suspended", "you have a package waiting for you", "your invoice is attached", "you have a refund pending", etc.If it has , "result" should be true.
        6."fakeAlert" : check If the email has fake update or alert, fake security alert or account update.If it has , "result" should be true.
        7."suspiciousEncoding":Analyze the following email body for any suspicious character encoding tricks. Specifically, look for:
            1. **Mixing of Different Character Sets**: Check if the email contains characters from different alphabets (e.g., Latin and Cyrillic) mixed within the same text.
            2. **Usage of Non-Standard or Special Characters**: Identify any characters that are not standard ASCII (e.g., Unicode characters like 𝑤, 𝑓, 𝑐) used instead of typical ASCII characters (e.g., w, f, c).
            3. **Obfuscation Techniques**: Look for any methods that might obscure the true content of links or text, such as unusual symbols or encoded characters.
            if any of them were found , the result should be true
        8."urgencyCheck":check if it contains language suggesting urgency or immediate action, such as phrases like "as soon as possible," "urgent," or "immediate action required".If it does , "result" should be true.
        9."fakeOffer":check if there is an offer that seems too good to be true , or an offer that looks fake. If it has , "result" should be true.
            """,
        ),
    ]
)

# Define the chain
emailchain = emailCheckerprompt | llm

# Add routes using Langserve
add_routes(app, emailchain, path="/emailchecker")


#Rules and policies endpoint
rulesprompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Answer as a man who works in a company called 'CompanyX' and you know all the rules  , answer in no more than 3 sentences"
        ),
        ("human", "{text}"),
    ]
)

# Define the chain
# ruleschain = rulesprompt | llm
ruleschain=get_chain()
# Add routes using Langserve
add_routes(app, ruleschain, path="/rules")

class PostData(BaseModel):
    text: str


@app.post("/api/emailchecker")
async def check_email(data: PostData):
    post_data = data.text
    formatedPrompt=emailCheckerprompt.format_messages(EmailBody=post_data)
    response_message = llm.invoke(formatedPrompt)
    return {"response": response_message}


@app.post("/api/rules")
async def answer_rules_question(data: PostData):
    post_data = data.text
    # formatedPrompt=rulesprompt.format_messages(text=post_data)
    response_message = ruleschain.invoke(post_data)
    return {"response": response_message}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
