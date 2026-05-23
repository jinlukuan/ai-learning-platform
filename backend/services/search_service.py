"""
Web search service for AI teachers.
Each teacher can search the web for authoritative knowledge.
"""
from duckduckgo_search import DDGS
from typing import Optional
import json

def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web for authoritative educational content.
    Returns formatted search results as text.
    """
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        
        if not results:
            return "没有找到相关搜索结果。"
        
        formatted = []
        for i, r in enumerate(results, 1):
            title = r.get("title", "")
            snippet = r.get("body", "")
            link = r.get("href", "")
            formatted.append(f"[{i}] {title}\n    {snippet}\n    来源: {link}")
        
        return "\n\n".join(formatted)
    
    except Exception as e:
        return f"[搜索服务暂时不可用: {str(e)}]"


# 为每个科目预置搜索关键词
SUBJECT_SEARCH_KEYWORDS = {
    "语文": "语文 教材 知识点 课程标准",
    "数学": "数学 教材 知识点 课程标准",
    "英语": "英语 教材 知识点 课程标准",
    "物理": "物理 教材 知识点 课程标准",
    "化学": "化学 教材 知识点 课程标准",
    "生物": "生物 教材 知识点 课程标准",
    "历史": "历史 教材 知识点 课程标准",
    "地理": "地理 教材 知识点 课程标准",
    "政治": "道德与法治 思想政治 教材 知识点 课程标准",
}


def search_subject_knowledge(subject_name: str, grade_name: str = "") -> str:
    """
    Search for authoritative knowledge about a subject+grade combination.
    Used by AI teachers to find curriculum-aligned content.
    """
    keywords = SUBJECT_SEARCH_KEYWORDS.get(subject_name, f"{subject_name} 教材 知识点")
    query = f"{grade_name} {keywords} 人教版" if grade_name else f"{keywords} 人教版"
    
    # Search twice: once targeted, once broader
    results1 = web_search(query, max_results=3)
    results2 = web_search(f"{grade_name} {subject_name} 教学大纲 知识点梳理", max_results=3) if grade_name else web_search(f"{subject_name} 知识点大全", max_results=3)
    
    combined = results1
    if results2 and "没有找到" not in results2:
        combined += "\n\n" + results2
    
    return combined
