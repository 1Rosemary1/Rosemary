import streamlit as st
import sqlite3
import os
import pandas as pd
from datetime import datetime
import io

# 数据库初始化函数
def init_database():
    """
    初始化SQLite数据库，创建必要的表
    """
    conn = sqlite3.connect('homework_system.db')
    cursor = conn.cursor()
    
    # 创建作业表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            due_date TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建提交表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER,
            student_name TEXT NOT NULL,
            file_name TEXT,
            file_content BLOB,
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            score INTEGER DEFAULT NULL,
            feedback TEXT DEFAULT NULL,
            FOREIGN KEY (assignment_id) REFERENCES assignments (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# 添加作业函数
def add_assignment(title, description, due_date):
    """
    添加新作业到数据库
    """
    conn = sqlite3.connect('homework_system.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO assignments (title, description, due_date)
        VALUES (?, ?, ?)
    ''', (title, description, due_date))
    conn.commit()
    conn.close()

# 获取所有作业函数
def get_assignments():
    """
    获取所有作业列表
    """
    conn = sqlite3.connect('homework_system.db')
    df = pd.read_sql_query('SELECT * FROM assignments ORDER BY created_at DESC', conn)
    conn.close()
    return df

# 提交作业函数
def submit_assignment(assignment_id, student_name, uploaded_file):
    """
    学生提交作业
    """
    conn = sqlite3.connect('homework_system.db')
    cursor = conn.cursor()
    
    file_content = uploaded_file.read() if uploaded_file else None
    file_name = uploaded_file.name if uploaded_file else None
    
    cursor.execute('''
        INSERT INTO submissions (assignment_id, student_name, file_name, file_content)
        VALUES (?, ?, ?, ?)
    ''', (assignment_id, student_name, file_name, file_content))
    
    conn.commit()
    conn.close()

# 获取提交记录函数
def get_submissions():
    """
    获取所有提交记录
    """
    conn = sqlite3.connect('homework_system.db')
    query = '''
        SELECT s.id, a.title as assignment_title, s.student_name, 
               s.file_name, s.submitted_at, s.score, s.feedback
        FROM submissions s
        JOIN assignments a ON s.assignment_id = a.id
        ORDER BY s.submitted_at DESC
    '''
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

# 评分函数
def grade_submission(submission_id, score, feedback):
    """
    教师给作业评分
    """
    conn = sqlite3.connect('homework_system.db')
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE submissions 
        SET score = ?, feedback = ?
        WHERE id = ?
    ''', (score, feedback, submission_id))
    conn.commit()
    conn.close()

# 下载文件函数
def download_file(submission_id):
    """
    下载提交的文件
    """
    conn = sqlite3.connect('homework_system.db')
    cursor = conn.cursor()
    cursor.execute('SELECT file_name, file_content FROM submissions WHERE id = ?', (submission_id,))
    result = cursor.fetchone()
    conn.close()
    return result

# 主应用程序
def main():
    """
    主应用程序入口
    """
    st.set_page_config(page_title="作业提交和评分系统", page_icon="📚", layout="wide")
    
    # 初始化数据库
    init_database()
    
    st.title("📚 个人项目作业提交和评分系统")
    st.markdown("---")
    
    # 侧边栏 - 用户身份选择
    st.sidebar.title("用户身份")
    user_role = st.sidebar.selectbox("请选择您的身份", ["学生", "教师"])
    
    if user_role == "学生":
        student_interface()
    else:
        teacher_interface()

# 学生界面
def student_interface():
    """
    学生操作界面
    """
    st.header("🎓 学生界面")
    
    # 显示可用作业
    st.subheader("可提交的作业")
    assignments = get_assignments()
    
    if assignments.empty:
        st.info("暂无可提交的作业")
        return
    
    # 选择作业
    assignment_options = {f"{row['title']} (截止: {row['due_date']})": row['id'] 
                         for _, row in assignments.iterrows()}
    
    selected_assignment = st.selectbox("选择要提交的作业", list(assignment_options.keys()))
    
    if selected_assignment:
        assignment_id = assignment_options[selected_assignment]
        
        # 显示作业详情
        assignment_info = assignments[assignments['id'] == assignment_id].iloc[0]
        st.info(f"**作业描述:** {assignment_info['description']}")
        
        # 提交表单
        with st.form("submission_form"):
            st.subheader("提交作业")
            student_name = st.text_input("学生姓名", placeholder="请输入您的姓名")
            uploaded_file = st.file_uploader("选择作业文件", type=['txt', 'pdf', 'doc', 'docx', 'py', 'zip'])
            
            submitted = st.form_submit_button("提交作业")
            
            if submitted:
                if student_name and uploaded_file:
                    submit_assignment(assignment_id, student_name, uploaded_file)
                    st.success("作业提交成功！")
                    st.balloons()
                else:
                    st.error("请填写学生姓名并上传文件")
    
    # 显示我的提交记录
    st.subheader("我的提交记录")
    student_name_filter = st.text_input("输入姓名查看提交记录", placeholder="请输入您的姓名")
    
    if student_name_filter:
        submissions = get_submissions()
        my_submissions = submissions[submissions['student_name'] == student_name_filter]
        
        if not my_submissions.empty:
            st.dataframe(my_submissions[['assignment_title', 'file_name', 'submitted_at', 'score', 'feedback']])
        else:
            st.info("暂无提交记录")

# 教师界面
def teacher_interface():
    """
    教师操作界面
    """
    st.header("👨‍🏫 教师界面")
    
    # 创建标签页
    tab1, tab2, tab3 = st.tabs(["发布作业", "查看提交", "评分管理"])
    
    with tab1:
        st.subheader("发布新作业")
        with st.form("assignment_form"):
            title = st.text_input("作业标题")
            description = st.text_area("作业描述")
            due_date = st.date_input("截止日期")
            
            if st.form_submit_button("发布作业"):
                if title and description:
                    add_assignment(title, description, str(due_date))
                    st.success("作业发布成功！")
                else:
                    st.error("请填写作业标题和描述")
        
        # 显示已发布的作业
        st.subheader("已发布的作业")
        assignments = get_assignments()
        if not assignments.empty:
            st.dataframe(assignments)
        else:
            st.info("暂无已发布的作业")
    
    with tab2:
        st.subheader("学生提交记录")
        submissions = get_submissions()
        
        if not submissions.empty:
            st.dataframe(submissions)
            
            # 文件下载功能
            st.subheader("下载提交文件")
            submission_ids = submissions['id'].tolist()
            selected_submission = st.selectbox("选择要下载的提交记录", submission_ids)
            
            if st.button("下载文件"):
                file_data = download_file(selected_submission)
                if file_data and file_data[1]:
                    st.download_button(
                        label="点击下载",
                        data=file_data[1],
                        file_name=file_data[0],
                        mime="application/octet-stream"
                    )
                else:
                    st.error("文件不存在或已损坏")
        else:
            st.info("暂无学生提交记录")
    
    with tab3:
        st.subheader("评分管理")
        submissions = get_submissions()
        
        if not submissions.empty:
            # 筛选未评分的提交
            ungraded = submissions[submissions['score'].isna()]
            
            if not ungraded.empty:
                st.write("**待评分的作业:**")
                st.dataframe(ungraded[['id', 'assignment_title', 'student_name', 'file_name', 'submitted_at']])
                
                # 评分表单
                with st.form("grading_form"):
                    submission_id = st.selectbox("选择要评分的提交", ungraded['id'].tolist())
                    score = st.slider("分数", 0, 100, 85)
                    feedback = st.text_area("评语")
                    
                    if st.form_submit_button("提交评分"):
                        grade_submission(submission_id, score, feedback)
                        st.success("评分提交成功！")
                        # 移除st.rerun()以避免错误，页面会在下次交互时自动更新
            else:
                st.info("所有作业都已评分完成")
            
            # 显示已评分的作业
            graded = submissions[submissions['score'].notna()]
            if not graded.empty:
                st.write("**已评分的作业:**")
                st.dataframe(graded)
        else:
            st.info("暂无提交记录")

if __name__ == "__main__":
    main()