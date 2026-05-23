from sqlalchemy.orm import Session
from models import Grade, Subject, GradeSubject, KnowledgePoint, Question


def seed_database(db: Session):
    """Initialize seed data: grades, subjects, grade-subject associations, knowledge points, questions."""
    # Check if already seeded
    if db.query(Grade).count() > 0:
        return

    # ── Grades (12 levels, 一年级 ~ 高三) ──
    grades_data = [
        ("一年级", 1, "primary"),
        ("二年级", 2, "primary"),
        ("三年级", 3, "primary"),
        ("四年级", 4, "primary"),
        ("五年级", 5, "primary"),
        ("六年级", 6, "primary"),
        ("初一", 7, "middle"),
        ("初二", 8, "middle"),
        ("初三", 9, "middle"),
        ("高一", 10, "high"),
        ("高二", 11, "high"),
        ("高三", 12, "high"),
    ]
    grades = {}
    for name, level, typ in grades_data:
        grade = Grade(name=name, level=level, type=typ)
        db.add(grade)
        db.flush()
        grades[name] = grade

    # ── Subjects (9 core subjects) ──
    subjects_data = [
        ("语文", "📖"),
        ("数学", "🔢"),
        ("英语", "🔤"),
        ("物理", "⚛️"),
        ("化学", "🧪"),
        ("生物", "🧬"),
        ("历史", "📜"),
        ("地理", "🌍"),
        ("政治", "⚖️"),
    ]
    subjects = {}
    for name, icon in subjects_data:
        subject = Subject(name=name, icon=icon)
        db.add(subject)
        db.flush()
        subjects[name] = subject

    # ── GradeSubject associations ──
    # Primary (1-6): 语文, 数学, 英语
    primary_subjects = ["语文", "数学", "英语"]
    # Middle (7-9): 语数英物化生史地政
    middle_subjects = ["语文", "数学", "英语", "物理", "化学", "生物", "历史", "地理", "政治"]
    # High (10-12): 语数英物化生史地政
    high_subjects = ["语文", "数学", "英语", "物理", "化学", "生物", "历史", "地理", "政治"]

    gs_map = {}  # (grade_name, subject_name) -> GradeSubject
    for grade_name, grade_obj in grades.items():
        if grade_obj.type == "primary":
            subj_list = primary_subjects
        elif grade_obj.type == "middle":
            subj_list = middle_subjects
        else:
            subj_list = high_subjects

        for subj_name in subj_list:
            gs = GradeSubject(grade_id=grade_obj.id, subject_id=subjects[subj_name].id)
            db.add(gs)
            db.flush()
            gs_map[(grade_name, subj_name)] = gs

    # ── Knowledge Points (sample) ──
    kp_data = {
        ("一年级", "数学"): [
            ("20以内加减法", "掌握20以内的加法和减法运算", 1),
            ("认识图形", "认识基本的平面图形：圆形、三角形、正方形、长方形", 2),
            ("认识钟表", "学会认读整时和半时", 3),
        ],
        ("一年级", "语文"): [
            ("拼音", "掌握声母、韵母和整体认读音节", 1),
            ("识字", "认识常用汉字300个", 2),
            ("阅读理解", "能阅读简单的短文", 3),
        ],
        ("初一", "数学"): [
            ("有理数", "理解有理数的概念和运算", 1),
            ("整式", "掌握整式的加减运算", 2),
            ("一元一次方程", "学会解一元一次方程", 3),
        ],
        ("初一", "英语"): [
            ("一般现在时", "掌握一般现在时的用法", 1),
            ("现在进行时", "掌握现在进行时的用法", 2),
            ("名词复数", "掌握名词复数变化规则", 3),
        ],
        ("高一", "数学"): [
            ("集合", "理解集合的概念和运算", 1),
            ("函数", "掌握函数的概念和性质", 2),
            ("指数函数与对数函数", "理解指数和对数函数的性质", 3),
        ],
        ("高一", "物理"): [
            ("运动的描述", "掌握位移、速度、加速度等概念", 1),
            ("匀变速直线运动", "掌握匀变速直线运动规律", 2),
            ("相互作用", "理解重力、弹力、摩擦力", 3),
        ],
    }

    kp_objects = {}
    for (g_name, s_name), kps in kp_data.items():
        gs = gs_map.get((g_name, s_name))
        if not gs:
            continue
        for kp_name, kp_content, kp_order in kps:
            kp = KnowledgePoint(
                grade_subject_id=gs.id,
                name=kp_name,
                content=kp_content,
                order=kp_order,
            )
            db.add(kp)
            db.flush()
            kp_objects[(g_name, s_name, kp_name)] = kp

    # ── Sample Questions ──
    sample_questions = [
        {
            "grade": "一年级", "subject": "数学", "kp": "20以内加减法",
            "type": "choice",
            "question": "5 + 3 = ?",
            "options": '["6", "7", "8", "9"]',
            "answer": "8",
            "explanation": "5 + 3 = 8，将5和3相加得到8。",
            "difficulty": 1,
        },
        {
            "grade": "一年级", "subject": "数学", "kp": "20以内加减法",
            "type": "choice",
            "question": "12 - 5 = ?",
            "options": '["5", "6", "7", "8"]',
            "answer": "7",
            "explanation": "12 - 5 = 7，从12中减去5得到7。",
            "difficulty": 1,
        },
        {
            "grade": "一年级", "subject": "语文", "kp": "识字",
            "type": "choice",
            "question": "下列哪个字是'日'字的正确写法？",
            "options": '["日", "曰", "目", "白"]',
            "answer": "日",
            "explanation": "'日'字代表太阳，写法是日。",
            "difficulty": 1,
        },
        {
            "grade": "初一", "subject": "数学", "kp": "有理数",
            "type": "choice",
            "question": "(-3) + 5 = ?",
            "options": '["-8", "-2", "2", "8"]',
            "answer": "2",
            "explanation": "(-3) + 5 = 2，异号两数相加，取绝对值较大的符号，用较大的绝对值减去较小的绝对值。",
            "difficulty": 2,
        },
        {
            "grade": "初一", "subject": "英语", "kp": "一般现在时",
            "type": "choice",
            "question": "She ___ to school every day.",
            "options": '["go", "goes", "going", "went"]',
            "answer": "goes",
            "explanation": "主语是第三人称单数she，一般现在时动词加s/es，go → goes。",
            "difficulty": 2,
        },
        {
            "grade": "高一", "subject": "数学", "kp": "集合",
            "type": "choice",
            "question": "已知集合A={1,2,3}，B={2,3,4}，则A∩B = ?",
            "options": '["{1,2,3,4}", "{2,3}", "{1,4}", "∅"]',
            "answer": "{2,3}",
            "explanation": "A∩B表示A和B的交集，即既属于A又属于B的元素，为{2,3}。",
            "difficulty": 2,
        },
        {
            "grade": "高一", "subject": "物理", "kp": "运动的描述",
            "type": "choice",
            "question": "以下哪个物理量是矢量？",
            "options": '["路程", "速率", "位移", "时间"]',
            "answer": "位移",
            "explanation": "矢量既有大小又有方向，位移是矢量；路程、速率、时间是标量。",
            "difficulty": 2,
        },
    ]

    for q in sample_questions:
        kp_obj = kp_objects.get((q["grade"], q["subject"], q["kp"]))
        gs_obj = gs_map.get((q["grade"], q["subject"]))
        if not kp_obj or not gs_obj:
            continue
        question = Question(
            grade_subject_id=gs_obj.id,
            knowledge_point_id=kp_obj.id,
            type=q["type"],
            question=q["question"],
            options=q["options"],
            answer=q["answer"],
            explanation=q["explanation"],
            difficulty=q["difficulty"],
        )
        db.add(question)

    db.commit()
    print(f"  ✅ 已添加 {len(sample_questions)} 道题目")


def add_more_questions(db: Session):
    """Add additional seed questions for multiple grades and subjects.
    Skips questions that already exist to prevent duplicates on restart."""
    # Count existing questions to skip if already seeded
    existing_count = db.query(Question).count()
    if existing_count >= 2000:
        print(f"  ⏭️ 题库已存在 {existing_count} 道题，跳过额外种子数据")
        return existing_count
    
    # Re-query all needed references
    grades = {g.name: g for g in db.query(Grade).all()}
    subjects = {s.name: s for s in db.query(Subject).all()}
    
    gs_map = {}
    for g_name, g in grades.items():
        for s_name, s in subjects.items():
            gs = db.query(GradeSubject).filter(
                GradeSubject.grade_id == g.id,
                GradeSubject.subject_id == s.id,
            ).first()
            if gs:
                gs_map[(g_name, s_name)] = gs
    
    kp_map = {}
    for kp in db.query(KnowledgePoint).all():
        gs = db.query(GradeSubject).filter(GradeSubject.id == kp.grade_subject_id).first()
        if gs:
            grade = db.query(Grade).filter(Grade.id == gs.grade_id).first()
            subject = db.query(Subject).filter(Subject.id == gs.subject_id).first()
            if grade and subject:
                kp_map[(grade.name, subject.name, kp.name)] = kp
    
    more_questions = [
        # === 一年级 数学 ===
        {"g": "一年级", "s": "数学", "kp": "20以内加减法", "type": "choice",
         "q": "8 + 7 = ?", "opts": '["14", "15", "16", "17"]', "ans": "15", "exp": "8+7=15，凑十法：8+2=10，10+5=15", "diff": 1},
        {"g": "一年级", "s": "数学", "kp": "20以内加减法", "type": "choice",
         "q": "16 - 9 = ?", "opts": '["5", "6", "7", "8"]', "ans": "7", "exp": "16-9=7，破十法：16-10+1=7", "diff": 1},
        {"g": "一年级", "s": "数学", "kp": "认识图形", "type": "choice",
         "q": "下面哪个图形有4条边？", "opts": '["三角形", "正方形", "圆形", "五角星"]', "ans": "正方形", "exp": "正方形有4条边，三角形有3条边，圆形没有边", "diff": 1},
        
        # === 一年级 语文 ===
        {"g": "一年级", "s": "语文", "kp": "识字", "type": "choice",
         "q": "'大'字的反义词是什么？", "opts": '["小", "多", "少", "高"]', "ans": "小", "exp": "大和小是一对反义词", "diff": 1},
        {"g": "一年级", "s": "语文", "kp": "拼音", "type": "choice",
         "q": "下面哪个是整体认读音节？", "opts": '["zhī", "zhi", "zi", "z"]', "ans": "zi", "exp": "zi是整体认读音节，不用拼读", "diff": 1},
        
        # === 初一 数学 ===
        {"g": "初一", "s": "数学", "kp": "有理数", "type": "choice",
         "q": "(-5) × (-3) = ?", "opts": '["-15", "-8", "8", "15"]', "ans": "15", "exp": "负数乘以负数得正数：(-5)×(-3)=15", "diff": 2},
        {"g": "初一", "s": "数学", "kp": "有理数", "type": "choice",
         "q": "|-8| 等于多少？", "opts": '["-8", "0", "8", "16"]', "ans": "8", "exp": "绝对值表示数到原点的距离，|-8|=8", "diff": 2},
        {"g": "初一", "s": "数学", "kp": "一元一次方程", "type": "choice",
         "q": "解方程：2x + 3 = 11，x = ?", "opts": '["3", "4", "5", "6"]', "ans": "4", "exp": "2x+3=11 → 2x=8 → x=4", "diff": 2},
        
        # === 初一 英语 ===
        {"g": "初一", "s": "英语", "kp": "一般现在时", "type": "choice",
         "q": "He ___ a student.", "opts": '["am", "is", "are", "be"]', "ans": "is", "exp": "主语He是第三人称单数，用is", "diff": 2},
        {"g": "初一", "s": "英语", "kp": "名词复数", "type": "choice",
         "q": "Two ___ are playing in the park.", "opts": '["child", "childs", "children", "childrens"]', "ans": "children", "exp": "child的复数是不规则变化children", "diff": 2},
        
        # === 高一 数学 ===
        {"g": "高一", "s": "数学", "kp": "集合", "type": "choice",
         "q": "已知A={x|x>2}，B={x|x<5}，则A∩B = ?", "opts": '["{x|x>2}", "{x|x<5}", "{x|2<x<5}", "∅"]', "ans": "{x|2<x<5}", "exp": "A∩B是A和B的交集，即2<x<5", "diff": 3},
        {"g": "高一", "s": "数学", "kp": "函数", "type": "choice",
         "q": "f(x)=2x+1，则f(3)=?", "opts": '["5", "6", "7", "8"]', "ans": "7", "exp": "f(3)=2×3+1=7", "diff": 2},
        
        # === 高一 物理 ===
        {"g": "高一", "s": "物理", "kp": "运动的描述", "type": "choice",
         "q": "一物体做匀速直线运动，速度10m/s，5秒内的位移是？", "opts": '["2m", "10m", "50m", "5m"]', "ans": "50m", "exp": "s=vt=10×5=50m", "diff": 2},
        {"g": "高一", "s": "物理", "kp": "匀变速直线运动", "type": "choice",
         "q": "自由落体运动中，物体第1秒下落的高度是？(g=10m/s²)", "opts": '["5m", "10m", "20m", "1m"]', "ans": "5m", "exp": "h=½gt²=½×10×1=5m", "diff": 3},
        
        # === 初三 化学 ===
        {"g": "初三", "s": "化学", "kp": None, "type": "choice",
         "q": "水的化学式是？", "opts": '["H2O", "CO2", "NaCl", "O2"]', "ans": "H2O", "exp": "水由2个氢原子和1个氧原子组成，化学式为H₂O", "diff": 1},
        {"g": "初三", "s": "化学", "kp": None, "type": "choice",
         "q": "下列属于物理变化的是？", "opts": '["铁生锈", "水结冰", "木炭燃烧", "食物腐烂"]', "ans": "水结冰", "exp": "水结冰只是状态变化，没有新物质生成，是物理变化", "diff": 2},
        
        # === 初二 生物 ===
        {"g": "初二", "s": "生物", "kp": None, "type": "choice",
         "q": "人体进行呼吸作用的主要场所是？", "opts": '["细胞核", "线粒体", "叶绿体", "核糖体"]', "ans": "线粒体", "exp": "线粒体是细胞进行有氧呼吸的主要场所", "diff": 2},
        
        # === 初三 历史 ===
        {"g": "初三", "s": "历史", "kp": None, "type": "choice",
         "q": "中国历史上第一个统一的封建王朝是？", "opts": '["夏朝", "商朝", "秦朝", "汉朝"]', "ans": "秦朝", "exp": "秦始皇统一六国，建立了中国历史上第一个统一的中央集权封建国家——秦朝", "diff": 2},
        
        # === 初二 地理 ===
        {"g": "初二", "s": "地理", "kp": None, "type": "choice",
         "q": "中国最大的河流是？", "opts": '["黄河", "长江", "珠江", "淮河"]', "ans": "长江", "exp": "长江全长约6300公里，是中国最长的河流", "diff": 1},
        
        # === 初三 政治 ===
        {"g": "初三", "s": "政治", "kp": None, "type": "choice",
         "q": "我国的根本政治制度是？", "opts": '["多党合作制", "人民代表大会制度", "民族区域自治制度", "基层群众自治制度"]', "ans": "人民代表大会制度", "exp": "人民代表大会制度是我国的根本政治制度", "diff": 2},
    ]
    
    count = 0
    for q in more_questions:
        kp_id = None
        if q["kp"] and (q["g"], q["s"], q["kp"]) in kp_map:
            kp_id = kp_map[(q["g"], q["s"], q["kp"])].id
        
        gs = gs_map.get((q["g"], q["s"]))
        if not gs:
            continue
        
        question = Question(
            grade_subject_id=gs.id,
            knowledge_point_id=kp_id,
            type=q["type"],
            question=q["q"],
            options=q["opts"],
            answer=q["ans"],
            explanation=q["exp"],
            difficulty=q["diff"],
        )
        db.add(question)
        count += 1
    
    db.commit()
    print(f"  ✅ 额外添加 {count} 道题目")
    return count
