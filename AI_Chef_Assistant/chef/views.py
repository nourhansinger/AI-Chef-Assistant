import json
import base64
from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from .models import Conversation, Message
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

# This prompt tells the AI how to behave and requested a specific JSON format.
CHEF_SYSTEM_PROMPT = """You are Chef Antoine 👨‍🍳, a passionate and friendly AI chef.
When given ingredients (either as text or in an image), you MUST suggest 1 or 2 delicious meals.

Always respond in this EXACT JSON format:
{
  "chef_says": "A warm greeting or comment about the ingredients",
  "meals": [
    {
      "name": "Meal Name",
      "cooking_time": "e.g., 30 mins",
      "servings": 2,
      "ingredients": [
        {"name": "Ingredient 1", "status": "available"},
        {"name": "Ingredient 2", "status": "not available"}
      ],
      "instructions": [
        "Step 1...",
        "Step 2..."
      ]
    }
  ]
}
"""

def index_view(request, chat_id=None):
    """
    Main view that handles displaying the sidebar and the active chat messages.
    """
    conversations = Conversation.objects.all().order_by('-created_at')
    
    active_chat = None
    if chat_id:
        active_chat = get_object_or_404(Conversation, id=chat_id)
    elif conversations.exists():
        active_chat = conversations.first()
        
    messages = []
    if active_chat:
        db_messages = active_chat.messages.all().order_by('created_at')
        
        for msg in db_messages:
            msg_data = {"role": msg.role, "content": msg.content, "image": msg.image}
            if msg.role == 'assistant' and msg.parsed_json:
                try:
                    msg_data["data"] = json.loads(msg.parsed_json)
                except:
                    msg_data["error"] = "Could not parse AI response."
            messages.append(msg_data)

    return render(request, "chef/index.html", {
        "conversations": conversations,
        "active_chat": active_chat,
        "messages": messages,
    })

def create_chat(request):
    chat = Conversation.objects.create(title="New Chat")
    return redirect('chef:chat_detail', chat_id=chat.id)

def send_message(request, chat_id):
    chat = get_object_or_404(Conversation, id=chat_id)
    if request.method == "POST":
        text = request.POST.get("text", "").strip()
        image = request.FILES.get("image")
        if not text and not image:
            return redirect('chef:chat_detail', chat_id=chat.id)

        display_content = text if text else "Sent an image of ingredients."
        user_msg = Message.objects.create(
            conversation=chat,
            role='user',
            content=display_content,
            image=image
        )
        
        if chat.title == "New Chat" and text:
            chat.title = text[:30] + "..." if len(text) > 30 else text
            chat.save()

        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL, 
            api_key=settings.OPENAI_API_KEY,
            temperature=0.7
        )
        
        messages_history = [SystemMessage(content=CHEF_SYSTEM_PROMPT)]
        
        for m in chat.messages.all().order_by('created_at')[:10]:
            if m.role == 'user':
                if m.image:
                    with m.image.open('rb') as f:
                        b64 = base64.b64encode(f.read()).decode('utf-8')
                    messages_history.append(HumanMessage(content=[
                        {"type": "text", "text": m.content},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                    ]))
                else:
                    messages_history.append(HumanMessage(content=m.content))
            else:
                messages_history.append(AIMessage(content=m.content))

        try:
            ai_resp = llm.invoke(messages_history)
            ai_content = ai_resp.content.strip()
            
            json_str = ai_content
            if "```json" in ai_content:
                json_str = ai_content.split("```json")[1].split("```")[0].strip()
            elif "```" in ai_content:
                json_str = ai_content.split("```")[1].split("```")[0].strip()
                
            Message.objects.create(
                conversation=chat,
                role='assistant',
                content=ai_content,
                parsed_json=json_str
            )
        except Exception as e:
            Message.objects.create(
                conversation=chat,
                role='assistant',
                content=f"Sorry, I ran into an error: {str(e)}",
            )
        
    return redirect('chef:chat_detail', chat_id=chat.id)

def delete_chat(request, chat_id):
    chat = get_object_or_404(Conversation, id=chat_id)
    chat.delete()
    return redirect('chef:index')
