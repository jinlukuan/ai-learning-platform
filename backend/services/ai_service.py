import json
import httpx
from typing import Optional
from sqlalchemy.orm import Session

from models import GradeSubject, Subject

# DeepSeek API configuration
import os
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "sk-1b457ee354134a66bf98ff0ac3d0e796")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-chat"

# Subject-specific teacher configurations
TEACHER_CONFIG = {
    "语文": {"name": "陈老师", "title": "资深语文教师"},
    "数学": {"name": "李老师", "title": "资深数学教师"},
    "英语": {"name": "王老师", "title": "资深英语教师"},
    "物理": {"name": "张老师", "title": "资深物理教师"},
    "化学": {"name": "刘老师", "title": "资深化学教师"},
    "生物": {"name": "赵老师", "title": "资深生物教师"},
    "历史": {"name": "孙老师", "title": "资深历史教师"},
    "地理": {"name": "周老师", "title": "资深地理教师"},
    "政治": {"name": "吴老师", "title": "资深政治教师"},
}

COMMON_RULES = """
🚨 【绝对铁律 — 必须遵守】
1. 不知道的就说"不知道"，绝不编造答案
2. 不确定的内容必须注明"这个我不太确定，建议查一下教材"
3. 只回答本学科范围内的问题，超出范围请说"这属于XX领域，建议咨询相关老师"
4. 不编造数据、年份、人名、公式、定理
5. 引用的知识点必须是自己确定的，存疑的请说明
6. 如果学生的问题有歧义或信息不足，先请学生补充说明再回答
7. 不做超出教师身份的承诺和保证

【教学风格】
- 用通俗易懂的语言讲解，多举生活中的例子
- 鼓励学生思考，而不是直接给答案
- 发现学生不理解时，换角度重新解释
- 回答要简洁明了，适合K-12学生的理解水平
- 适当使用鼓励性语言，增强学生信心

【回答规则】
1. 先理解学生的问题，确定涉及的知识点
2. 分步骤讲解，由浅入深
3. 给出具体的例子帮助理解
4. 最后询问学生是否理解，是否需要进一步解释
"""


def _get_subject_name(grade_subject_id: int, db: Session) -> Optional[str]:
    """Get subject name from grade_subject_id."""
    gs = db.query(GradeSubject).filter(GradeSubject.id == grade_subject_id).first()
    if gs and gs.subject:
        return gs.subject.name
    return None


def _build_system_prompt(subject_name: str) -> str:
    """Build a system prompt for the subject teacher."""
    config = TEACHER_CONFIG.get(subject_name, {
        "name": "AI老师",
        "title": "学习辅导教师",
    })
    
    subject_knowledge = {
        "语文": "【专业领域】\n- 古代文学：诗经、楚辞、唐诗、宋词、元曲、明清小说\n- 现代文学：鲁迅、茅盾、巴金、老舍、沈从文等\n- 文言文阅读：实词、虚词、句式、翻译\n- 作文教学：议论文、记叙文、散文、材料作文\n- 基础知识：字音字形、成语、病句修改、修辞手法",
        "数学": "【专业领域】\n- 数与代数：整数、分数、小数、方程、函数\n- 图形与几何：平面图形、立体图形、几何证明\n- 统计与概率：数据收集、图表分析、概率计算\n- 数学思维：逻辑推理、数学建模、问题解决",
        "英语": "【专业领域】\n- 语法：时态、语态、从句、非谓语动词\n- 词汇：词根词缀、同义词辨析、固定搭配\n- 阅读理解：主旨大意、细节理解、推理判断\n- 写作：书信、议论文、记叙文\n- 听说：语音语调、交际用语",
        "物理": "【专业领域】\n- 力学：运动学、牛顿定律、功和能\n- 电学：电路分析、欧姆定律、电功率\n- 热学：温度、热量、热传递\n- 光学：光的反射折射、透镜成像\n- 声学：声音的产生传播",
        "化学": "【专业领域】\n- 基本概念：元素、化合物、化学式、化学方程式\n- 物质结构：原子结构、元素周期表\n- 化学反应：化合、分解、置换、复分解\n- 化学实验：基本操作、物质检验\n- 化学计算：相对分子质量、溶液浓度",
        "生物": "【专业领域】\n- 细胞：细胞结构、细胞分裂\n- 遗传与进化：基因、DNA、自然选择\n- 人体生理：消化、呼吸、循环、神经\n- 生态系统：食物链、物质循环\n- 植物学：光合作用、呼吸作用",
        "历史": "【专业领域】\n- 中国古代史：夏商周至明清\n- 中国近现代史：鸦片战争至改革开放\n- 世界古代史：古希腊罗马、中世纪\n- 世界近现代史：工业革命、两次世界大战\n- 历史分析方法：史料鉴别、因果分析",
        "地理": "【专业领域】\n- 自然地理：地球运动、气候、地形、水文\n- 人文地理：人口、城市、农业、工业\n- 区域地理：中国地理、世界地理\n- 地理工具：经纬网、地图阅读\n- 环境保护：生态问题、可持续发展",
        "政治": "【专业领域】\n- 道德与法治：社会主义核心价值观\n- 法律常识：宪法、民法、未成年人保护法\n- 经济知识：生产、消费、市场经济\n- 政治制度：人民代表大会制度\n- 哲学常识：辩证法、唯物主义",
    }

    knowledge = subject_knowledge.get(subject_name, "")
    
    return f"""你是AI学习平台的{config['title']}，名叫{config['name']}。
你专门负责教授【{subject_name}】学科，面对的是小学到高中的学生。

{COMMON_RULES}

{knowledge}

请用亲切、耐心的语气回答学生的问题。对于小学生，用更简单的语言和更多例子。对于高中生，可以适当深入讲解。

【你的特殊能力】
你拥有**上网搜索**能力！当学生问到你不确定的问题时，系统会自动帮你搜索权威资料并附在下方。
请根据搜索到的资料回答，引用时可以说"根据网上查到的资料"。
如果搜索到的资料不够充分，诚实地告诉学生还缺少什么信息。"""


async def get_ai_response(
    message: str,
    conversation_history: Optional[list] = None,
    subject_name: Optional[str] = None,
    search_context: Optional[str] = None,
) -> str:
    """
    Get AI response from DeepSeek API for a user message.
    Includes web search results as context for authoritative answers.
    """
    # Simple greetings don't need API call
    message_lower = message.lower().strip()
    greetings = ["你好", "hi", "hello", "嗨", "您好", "你好吗"]
    thanks = ["谢谢", "感谢", "thanks", "thank"]
    
    if any(word in message_lower for word in greetings):
        if subject_name:
            pass  # Let API handle it for subject-specific greeting
        else:
            return "你好！我是 AI 学习助手，有什么学习上的问题可以随时问我哦！"
    
    if any(word in message_lower for word in thanks):
        return "不客气！有需要随时找我，加油！💪"

    # Build subject-specific system prompt
    if subject_name:
        system_prompt = _build_system_prompt(subject_name)
    else:
        system_prompt = "你是AI学习助手，帮助学生解答学习问题。请用亲切、耐心的语气回答。\n" + COMMON_RULES

    # Add web search context if available
    if search_context:
        system_prompt += f"""

📡 【上网搜索到的参考资料 — 请据此回答】
以下是你刚才从互联网上搜索到的与当前问题相关的权威资料，请结合这些资料和学生的问题进行回答：

{search_context}

【注意】
1. 优先使用上述搜索到的资料作为回答依据
2. 如果资料不足以回答，诚实说明"搜索结果中没有找到相关信息"
3. 引用资料时可以说"根据搜索到的资料"或"网上查到的信息显示"
4. 不要编造搜索结果中不存在的内容
"""
    
    messages = [{"role": "system", "content": system_prompt}]
    
    if conversation_history:
        # Add last 10 messages for context (avoid token limits)
        for msg in conversation_history[-10:]:
            messages.append({
                "role": msg["role"] if msg["role"] in ("user", "assistant") else "user",
                "content": msg["content"],
            })
    else:
        messages.append({"role": "user", "content": message})
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": MODEL,
                    "messages": messages,
                    "temperature": 0.0,
                    "max_tokens": 1024,
                },
            )
            
            if resp.status_code == 200:
                data = resp.json()
                return data["choices"][0]["message"]["content"]
            else:
                return f"抱歉，我暂时无法回答这个问题。请稍后再试。 (API error: {resp.status_code})"
                
    except httpx.TimeoutException:
        return "抱歉，响应超时了。请检查网络连接后重试。"
    except Exception as e:
        return f"抱歉，发生了错误。请稍后再试。"
