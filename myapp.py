import json
import os
from pathlib import Path

import streamlit as st

from lang import setup, t

# 1. إعداد الصفحة والستايل والاسم المعتمد
st.set_page_config(page_title="MY ACADEMIC TRACKER", layout="wide")

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
    
    .stApp {
        background: radial-gradient(circle at 20% 30%, #4a0e4e 0%, #1a1a2e 50%, #000000 100%),
                    radial-gradient(circle at 80% 70%, #830d2d 0%, #1a1a2e 50%, #000000 100%);
        background-attachment: fixed;
        font-family: 'Inter', sans-serif !important;
    }

    h1, h2, h3, label, p { color: #ffffff !important; font-family: 'Inter', sans-serif !important; }

    input { background-color: #ffffff !important; color: #000000 !important; border-radius: 10px !important; font-weight: 600 !important; }
    
    .stTabs [data-baseweb="tab"] { background: rgba(255, 255, 255, 0.05) !important; border-radius: 12px !important; color: #bbbbbb !important; padding: 10px 20px !important; }
    .stTabs [aria-selected="true"] { background: #5d3fd3 !important; color: white !important; border: 1px solid #ff007f !important; }
    
    .stButton button, .stDownloadButton button, .stFormSubmitButton button { background: rgba(255,255,255,0.12) !important; border: 1px solid rgba(255,255,255,0.35) !important; color: #ffffff !important; }
    [data-testid="stAlert"] p { color: #14213d !important; font-weight: 600; }
    [data-testid="stFileUploaderDropzone"] * { color: #14213d !important; }

    .footer { text-align: center; padding: 20px; color: rgba(255,255,255,0.6); margin-top: 50px; font-size: 14px; }
    </style>
    """, unsafe_allow_html=True)

# زرار اللغة، واتجاه الصفحة من اليمين للشمال في العربي
setup("Almarai", ".grade { border-left: 0 !important; border-right: 12px solid; }", keep=("goal",))

# ---------------------------------------------------------
# نظام تقديرات جامعة الدلتا (كلية الذكاء الاصطناعي)
# ---------------------------------------------------------

# الحد الأدنى للنسبة المئوية لكل تقدير (لتحليل الفاينال)
DELTA_THRESHOLDS = {
    "A+": 0.97, "A": 0.93, "A-": 0.89,
    "B+": 0.84, "B": 0.80, "B-": 0.76,
    "C+": 0.73, "C": 0.70, "C-": 0.67,
    "D+": 0.64, "D": 0.60
}

def grade_name(grade):
    """يحافظ على مكان علامة + و- جنب الحرف في الكتابة العربي."""
    return t(grade, f"\u200e{grade}\u200e")


# دالة تحويل نقاط الـ GPA لتقدير وصفي (بناءً على المادة 16)
def get_delta_feedback(gpa_val):
    if gpa_val >= 4.0: return t("A+ / A (Excellent)", "‎A+ / A‎ (ممتاز)"), t("🔥 AI Legend Status! Outstanding Work.", "🔥 أسطورة الكلية! شغل استثنائي."), "#00ffcc"
    elif gpa_val >= 3.7: return t("A- (Excellent)", "‎A-‎ (ممتاز)"), t("🌟 Brilliant! You're dominating the AI track.", "🌟 رائع! مستوى متميز في مسار الذكاء الاصطناعي."), "#00d4ff"
    elif gpa_val >= 3.3: return t("B+ (Very Good)", "‎B+‎ (جيد جداً)"), t("👍 Very Good! Keep that momentum going.", "👍 جيد جدًا! حافظ على هذا المستوى."), "#ccff00"
    elif gpa_val >= 3.0: return t("B (Very Good)", "‎B‎ (جيد جداً)"), t("📈 Good Effort! Success is on your horizon.", "📈 مجهود جيد! النجاح قريب."), "#ffcc00"
    elif gpa_val >= 2.7: return t("B- (Very Good)", "‎B-‎ (جيد جداً)"), t("✨ Solid! You have more potential to show.", "✨ مستوى ثابت، ولديك إمكانات أكبر."), "#ff9100"
    elif gpa_val >= 2.3: return t("C+ (Good)", "‎C+‎ (جيد)"), t("🎯 You're on track, keep pushing for more.", "🎯 على الطريق الصحيح، واصل التقدم."), "#ffcc00"
    elif gpa_val >= 2.0: return t("C (Good)", "‎C‎ (جيد)"), t("📚 Stay focused, you can surely improve.", "📚 ركّز أكثر، والتحسن ممكن بالتأكيد."), "#ffa500"
    elif gpa_val >= 1.7: return t("C- (Pass)", "‎C-‎ (مقبول)"), t("⚠️ Caution! Need to tighten your study plan.", "⚠️ انتبه! خطة المذاكرة تحتاج إلى ضبط."), "#ff4b4b"
    elif gpa_val >= 1.3: return t("D+ (Pass)", "‎D+‎ (مقبول)"), t("📉 Warning! Your GPA needs urgent care.", "📉 تحذير! المعدل يحتاج إلى اهتمام عاجل."), "#ff4b4b"
    elif gpa_val >= 1.0: return t("D (Pass)", "‎D‎ (مقبول)"), t("📉 Minimum Pass. Review your strategy!", "📉 الحد الأدنى للنجاح. راجع خطتك!"), "#ff4b4b"
    else: return t("F / FF (Fail)", "‎F / FF‎ (رسوب/حرمان)"), t("💪 Resilience is key to success! Try again harder.", "💪 الإصرار مفتاح النجاح! حاول مرة أخرى."), "#ff0000"

# ---------------------------------------------------------

# البيانات بتتحفظ في ملف جنب البرنامج، فمش بتضيع لما الصفحة تتحدث أو البرنامج يتقفل
DATA_FILE = Path(__file__).resolve().parent / "tracker_data.json"
# على الإنترنت كل الزوار على نفس السيرفر، فمش بنحفظ ملف هناك: كل واحد بياناته في جلسته وبينزّل نسخته
ONLINE = Path("/mount/src").exists() or os.environ.get("TRACKER_ONLINE") == "1"
EMPTY = {"courses": [], "old_cgpa": 0.0, "old_hrs": 0}


def clean_data(raw):
    """Keep only well-formed values, so a damaged or foreign file cannot break the app."""
    data = dict(EMPTY, courses=[])
    if not isinstance(raw, dict):
        raise ValueError("not a tracker file")
    for c in raw.get("courses", []):
        item = {"name": str(c["name"]), "hrs": int(c["hrs"]), "m_max": int(c["m_max"]),
                "cl_max": int(c["cl_max"]), "f_m": int(c["f_m"])}
        item["total"] = item["m_max"] + item["cl_max"] + item["f_m"]
        item["m_got"] = min(float(c.get("m_got", 0)), item["m_max"])
        item["cl_got"] = min(float(c.get("cl_got", 0)), item["cl_max"])
        data["courses"].append(item)
    data["old_cgpa"] = min(max(float(raw.get("old_cgpa", 0)), 0.0), 4.0)
    data["old_hrs"] = max(int(raw.get("old_hrs", 0)), 0)
    return data


def load_data():
    if ONLINE or not DATA_FILE.exists():
        return dict(EMPTY, courses=[])
    try:
        return clean_data(json.loads(DATA_FILE.read_text(encoding="utf-8")))
    except (ValueError, KeyError, TypeError, AttributeError):
        DATA_FILE.replace(DATA_FILE.with_suffix(".damaged.json"))
        st.warning(t("The saved file could not be read. A copy was kept as tracker_data.damaged.json.", "تعذرت قراءة الملف المحفوظ. تم الاحتفاظ بنسخة منه باسم tracker_data.damaged.json."))
        return dict(EMPTY, courses=[])


def as_text():
    return json.dumps({k: st.session_state[k] for k in EMPTY}, ensure_ascii=False, indent=2)


def save_data():
    if ONLINE:
        return
    tmp = DATA_FILE.with_suffix(".tmp")
    tmp.write_text(as_text(), encoding="utf-8")
    tmp.replace(DATA_FILE)


if "courses" not in st.session_state:
    for key, value in load_data().items():
        st.session_state[key] = value

st.title(t("🚀 MY ACADEMIC TRACKER", "🚀 متابعة دراستي"))

tab1, tab2, tab3, tab4 = st.tabs([t("📝 Setup Courses", "📝 تسجيل المواد"), t("🎯 Target Analyzer", "🎯 درجة الفاينال المطلوبة"), t("📊 GPA Converter", "📊 تحويل المعدل"), t("📉 Cumulative GPA", "📉 المعدل التراكمي")])

# --- الصفحة الأولى: تسجيل المادة ---
with tab1:
    st.subheader(t("Step 1: Build Your Course List", "الخطوة 1: سجّل موادك"))
    with st.form("setup_form", clear_on_submit=True):
        col_n, col_h = st.columns([2, 1])
        name = col_n.text_input(t("Course Name", "اسم المادة"))
        hrs = col_h.number_input(t("Credit Hours", "الساعات المعتمدة"), min_value=1, max_value=5, value=3)
        
        c1, c2, c3 = st.columns(3)
        m_max = c1.number_input(t("Midterm Max", "درجة الميدتيرم"), min_value=0, value=20)
        cl_max = c2.number_input(t("Classwork Max", "درجة أعمال السنة"), min_value=0, value=20)
        f_max = c3.number_input(t("Final Max", "درجة الفاينال"), min_value=1, value=60)
        
        if st.form_submit_button(t("REGISTER COURSE", "تسجيل المادة")):
            name = name.strip()
            if not name:
                st.error(t("Write the course name first.", "اكتب اسم المادة أولًا."))
            elif any(c["name"].lower() == name.lower() for c in st.session_state.courses):
                st.error(t(f"{name} is already in your list.", f"المادة {name} موجودة في القائمة بالفعل."))
            else:
                st.session_state.courses.append({
                    "name": name, "hrs": hrs,
                    "total": m_max+cl_max+f_max,
                    "f_m": f_max, "m_max": m_max, "cl_max": cl_max,
                    "m_got": 0.0, "cl_got": 0.0
                })
                save_data()
                st.success(t(f"Successfully Added: {name}", f"تمت إضافة: {name}"))

    for i, c in enumerate(st.session_state.courses):
        left, right = st.columns([5, 1])
        left.write(t(f"**{c['name']}** | {c['hrs']} credits | total {c['total']}", f"**{c['name']}** | الساعات {c['hrs']} | المجموع {c['total']}"))
        if right.button(t("Remove", "حذف"), key=f"rm_{c['name']}"):
            st.session_state.courses.pop(i)
            save_data()
            st.rerun()

    if ONLINE:
        st.info(t("Your data stays in this tab only. Download a backup before you close it.", "بياناتك موجودة في هذه الصفحة فقط. نزّل نسخة احتياطية قبل إغلاقها."))

    with st.expander(t("Backup", "نسخة احتياطية")):
        st.download_button(t("Download my data", "تنزيل بياناتي"), as_text(), "tracker_backup.json", "application/json")
        backup = st.file_uploader(t("Restore from a backup", "استرجاع من نسخة احتياطية"), type="json")
        if backup is not None and st.button(t("Replace my data with this backup", "استبدال بياناتي بهذه النسخة")):
            try:
                restored = clean_data(json.loads(backup.getvalue().decode("utf-8")))
            except (ValueError, KeyError, TypeError, AttributeError):
                st.error(t("This file is not a tracker backup. Nothing was changed.", "هذا الملف ليس نسخة احتياطية من البرنامج. لم يتغير شيء."))
            else:
                for key, value in restored.items():
                    st.session_state[key] = value
                save_data()
                st.rerun()

# --- الصفحة الثانية: تارجت أناليزر (حساب الفاينال بناءً على لائحة الدلتا) ---
with tab2:
    st.subheader(t("Step 2: Analyze Final Exam Target", "الخطوة 2: احسب الدرجة المطلوبة في الفاينال"))
    if not st.session_state.courses:
        st.warning(t("Please setup your courses first in the first tab.", "سجّل موادك أولًا من التبويب الأول."))
    else:
        sel = st.selectbox(t("Select Course to Analyze", "اختر المادة"), [c['name'] for c in st.session_state.courses], key="course")
        cd = next(i for i in st.session_state.courses if i["name"] == sel)
        
        col_in1, col_in2 = st.columns(2)
        m_got = col_in1.number_input(t(f"Your Midterm Score (Max {cd['m_max']})", f"درجتك في الميدتيرم (من {cd['m_max']})"), min_value=0.0, max_value=float(cd['m_max']), value=float(cd['m_got']), key=f"m_{sel}")
        cl_got = col_in2.number_input(t(f"Your Classwork Score (Max {cd['cl_max']})", f"درجتك في أعمال السنة (من {cd['cl_max']})"), min_value=0.0, max_value=float(cd['cl_max']), value=float(cd['cl_got']), key=f"cl_{sel}")
        if (m_got, cl_got) != (cd["m_got"], cd["cl_got"]):
            cd["m_got"], cd["cl_got"] = m_got, cl_got
            save_data()
        
        target_g = st.selectbox(t("Your Goal Grade (Delta Scale)", "التقدير الذي تريده (لائحة الدلتا)"), list(DELTA_THRESHOLDS.keys()), format_func=grade_name, key="goal")
        shown_g = grade_name(target_g)
        
        # العملية الحسابية بناءً على النسبة المئوية للتقدير المختار
        needed = (DELTA_THRESHOLDS[target_g] * cd['total']) - (m_got + cl_got)
        
        if st.button(t("Analyze Target Now", "احسب الآن")):
            if needed > cd['f_m']: 
                st.error(t(f"Target too high! To get {target_g} you need {needed:.1f} marks, but Final is {cd['f_m']}.", f"الهدف أعلى من الممكن! للحصول على {shown_g} تحتاج {needed:.1f} درجة، والفاينال من {cd['f_m']} فقط."))
            elif needed <= 0: 
                st.success(t(f"Target already reached for {target_g}! Focus on perfection in the final.", f"وصلت بالفعل إلى تقدير {shown_g}! ركّز على أفضل أداء في الفاينال."))
            else: 
                st.info(t(f"To get {target_g}, you need to score at least **{needed:.1f}** out of **{cd['f_m']}** in the Final Exam.", f"للحصول على {shown_g} تحتاج على الأقل **{needed:.1f}** من **{cd['f_m']}** في الفاينال."))

# --- الصفحة الثالثة: محول الـ GPA ---
with tab3:
    st.subheader(t("Step 3: Instant Grade Converter", "الخطوة 3: حوّل المعدل إلى تقدير"))
    user_gpa = st.number_input(t("Type your Term GPA (0.0 - 4.0):", "اكتب معدل الترم (من 0.0 إلى 4.0):"), 0.0, 4.0, step=0.01, key="term_gpa")
    
    if st.button(t("Show My Standing", "اعرض تقديري")):
        grade_letter, msg, color = get_delta_feedback(user_gpa)
        st.markdown(f"""
            <div class="grade" style="background: rgba(255,255,255,0.08); padding: 30px; border-radius: 20px; border-left: 12px solid; border-color: {color};">
                <h1 style="color: {color} !important; margin: 0; font-size: 3.5rem;">{grade_letter}</h1>
                <h3 style="margin-top: 15px; font-weight: 400;">{msg}</h3>
            </div>
        """, unsafe_allow_html=True)

# --- الصفحة الرابعة: الـ CGPA التراكمي ---
with tab4:
    st.subheader(t("Step 4: Cumulative GPA Tracker", "الخطوة 4: المعدل التراكمي"))
    colA, colB = st.columns(2)
    old_cgpa = colA.number_input(t("Previous CGPA", "المعدل التراكمي السابق"), key="prev_gpa", format="%.2f", min_value=0.0, max_value=4.0, value=float(st.session_state.old_cgpa))
    old_hrs = colB.number_input(t("Total Previous Credit Hours", "مجموع الساعات السابقة"), key="prev_hrs", min_value=0, value=int(st.session_state.old_hrs))
    if (old_cgpa, old_hrs) != (st.session_state.old_cgpa, st.session_state.old_hrs):
        st.session_state.old_cgpa, st.session_state.old_hrs = old_cgpa, old_hrs
        save_data()
    cur_gpa_c = colA.number_input(t("Current Term GPA", "معدل الترم الحالي"), key="cur_gpa", format="%.2f", min_value=0.0, max_value=4.0)
    cur_hrs_c = colB.number_input(t("Current Term Credit Hours", "ساعات الترم الحالي"), key="cur_hrs", min_value=0)
    
    if st.button(t("Calculate Final CGPA", "احسب المعدل التراكمي")):
        total_points = (old_cgpa * old_hrs) + (cur_gpa_c * cur_hrs_c)
        total_hours = old_hrs + cur_hrs_c
        final_cgpa = total_points / total_hours if total_hours > 0 else 0
        
        st.markdown(f"""
            <div style="background: rgba(255,255,255,0.1); padding: 30px; border-radius: 20px; text-align: center; border: 1px solid #5d3fd3;">
                <h3 style="margin: 0; opacity: 0.8; text-align: center;">{t("Your Final Cumulative GPA:", "معدلك التراكمي النهائي:")}</h3>
                <h1 style="color: #ff007f !important; font-size: 4rem; margin: 10px 0;">{final_cgpa:.2f}</h1>
            </div>
        """, unsafe_allow_html=True)

st.markdown(f'<div class="footer">{t("MADE BY ENG HANAN DAHI | DELTA UNIVERSITY - FACULTY OF AI", "تصميم المهندسة حنان ضاحي | جامعة الدلتا - كلية الذكاء الاصطناعي")}</div>', unsafe_allow_html=True)
