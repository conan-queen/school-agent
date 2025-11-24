# main.py
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import httpx
import os
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

# 调试：确认 .env 是否加载成功
print("✅ .env 已加载")
print("🔑 DASHSCOPE_API_KEY 是否存在:", "是" if os.getenv("DASHSCOPE_API_KEY") else "否")
if os.getenv("DASHSCOPE_API_KEY"):
    print("🔑 密钥前5位:", os.getenv("DASHSCOPE_API_KEY")[:5])

app = FastAPI()

# 挂载静态文件目录（用于提供 index.html 和前端资源）
app.mount("/static", StaticFiles(directory="static"), name="static")

# 从环境变量获取 API Key
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")

async def call_qwen(prompt: str) -> str:
    """调用通义千问 API（DashScope）"""
    if not DASHSCOPE_API_KEY:
        return "❌ 未配置 DASHSCOPE_API_KEY，请检查 .env 文件。"

    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    headers = {
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "qwen-turbo",  # 推荐使用 qwen-turbo（免费、快速、默认开通）
        "input": {
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是一个亲切、耐心的小学/中学生活助手，名叫‘小知’。"
                        "你专注于帮助中小学生解决学习、交友、情绪、作业等问题。"
                        "回答要简短、温暖、积极，避免复杂术语。"
                        "如果问题与中小学生活无关，请友好地引导回主题。"
                    )
                },
                {"role": "user", "content": prompt}
            ]
        }
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=data)
            if response.status_code == 200:
                result = response.json()
                # 🔥 新版 DashScope 返回文本在 output.text
                return result["output"]["text"]
            else:
                # 打印详细错误信息，便于排查
                print(f"⚠️ DashScope API 错误 - 状态码: {response.status_code}")
                print(f"响应内容: {response.text}")
                return "小知暂时无法回答，请稍后再试~"
    except Exception as e:
        print(f"💥 请求异常: {str(e)}")
        return "网络出错了，请检查连接或稍后再试~"

@app.get("/", response_class=HTMLResponse)
async def home():
    """返回聊天界面"""
    with open("static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())

@app.post("/chat")
async def chat(request: Request):
    """接收用户消息，返回 AI 回复"""
    try:
        body = await request.json()
        user_message = body.get("message", "").strip()
        if not user_message:
            return {"reply": "请输入你想说的话哦~"}
        bot_reply = await call_qwen(user_message)
        return {"reply": bot_reply}
    except Exception as e:
        print(f"❌ /chat 接口异常: {str(e)}")
        return {"reply": "服务器内部错误，请稍后再试。"}
    