import streamlit as st
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple


# -----------------------------
# 세션 상태 초기화 및 데이터 모델
# -----------------------------
def initialize_session_state() -> None:
    """앱 최초 실행 시 세션 상태 키들을 초기화한다."""
    if "todos" not in st.session_state:
        st.session_state.todos: List[Dict] = []
    if "next_id" not in st.session_state:
        st.session_state.next_id: int = 1
    if "last_saved_at" not in st.session_state:
        st.session_state.last_saved_at: Optional[str] = None
    if "ui" not in st.session_state:
        st.session_state.ui = {
            "search": "",
            "filter": "전체",
            "sort": "기한순(오름차순, 우선순위 반영)",
        }


# -----------------------------
# 유틸리티
# -----------------------------
PRIORITY_LABELS = ["높음", "보통", "낮음"]
PRIORITY_RANK = {"높음": 0, "보통": 1, "낮음": 2}


def now_iso() -> str:
    """현재 시각을 ISO 포맷 문자열로 반환(세션 저장용)."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def priority_rank(label: str) -> int:
    """우선순위 라벨을 정렬용 랭크로 변환."""
    return PRIORITY_RANK.get(label, 9)


def normalize_due(d: Optional[date]) -> Tuple[int, Optional[date]]:
    """기한 정렬을 위해 (None 여부, 날짜) 튜플 반환. None은 가장 뒤로 정렬."""
    if d is None:
        return (1, None)
    return (0, d)


# -----------------------------
# CRUD 동작
# -----------------------------
def add_todo(title: str, description: str, priority: str, due: Optional[date]) -> None:
    """새 작업을 생성하여 세션 상태에 추가."""
    new_id = st.session_state.next_id
    st.session_state.next_id += 1

    st.session_state.todos.append(
        {
            "id": new_id,
            "title": title.strip(),
            "description": description.strip(),
            "priority": priority,
            "due": due,
            "created_at": datetime.now(),
            "completed": False,
        }
    )
    st.session_state.last_saved_at = now_iso()


def update_todo(
    todo_id: int,
    title: str,
    description: str,
    priority: str,
    due: Optional[date],
) -> None:
    """기존 작업의 필드를 갱신."""
    for item in st.session_state.todos:
        if item["id"] == todo_id:
            item["title"] = title.strip()
            item["description"] = description.strip()
            item["priority"] = priority
            item["due"] = due
            st.session_state.last_saved_at = now_iso()
            return


def delete_todo(todo_id: int) -> None:
    """지정한 작업을 삭제."""
    st.session_state.todos = [t for t in st.session_state.todos if t["id"] != todo_id]
    st.session_state.last_saved_at = now_iso()


def toggle_complete(todo_id: int, completed: bool) -> None:
    """완료 여부를 토글."""
    for item in st.session_state.todos:
        if item["id"] == todo_id:
            item["completed"] = completed
            st.session_state.last_saved_at = now_iso()
            return


def clear_completed() -> None:
    """완료된 작업을 일괄 삭제."""
    st.session_state.todos = [t for t in st.session_state.todos if not t["completed"]]
    st.session_state.last_saved_at = now_iso()


# -----------------------------
# 조회, 검색/필터/정렬
# -----------------------------
def filter_tasks(tasks: List[Dict], status_filter: str) -> List[Dict]:
    """상태 필터(전체/진행중/완료)에 따라 작업을 필터링."""
    if status_filter == "전체":
        return tasks
    if status_filter == "진행중":
        return [t for t in tasks if not t["completed"]]
    if status_filter == "완료":
        return [t for t in tasks if t["completed"]]
    return tasks


def search_tasks(tasks: List[Dict], query: str) -> List[Dict]:
    """제목에 대한 간단한 부분 일치 검색(대소문자 무시)."""
    q = (query or "").strip().lower()
    if not q:
        return tasks
    return [t for t in tasks if q in t["title"].lower()]


def sort_tasks(tasks: List[Dict], sort_option: str) -> List[Dict]:
    """정렬 옵션에 따라 작업을 정렬.

    - 기본: 기한 오름차순, 우선순위 높은 항목 우선, 생성일 오름차순
    - 우선순위순: 우선순위 높은 항목 우선, 기한 오름차순, 생성일 오름차순
    """
    if sort_option.startswith("기한순"):
        return sorted(
            tasks,
            key=lambda t: (
                normalize_due(t.get("due")),
                priority_rank(t.get("priority", "보통")),
                t.get("created_at", datetime.min),
            ),
        )
    if sort_option.startswith("우선순위순"):
        return sorted(
            tasks,
            key=lambda t: (
                priority_rank(t.get("priority", "보통")),
                normalize_due(t.get("due")),
                t.get("created_at", datetime.min),
            ),
        )
    # fallback: 생성일순
    return sorted(tasks, key=lambda t: t.get("created_at", datetime.min))


# -----------------------------
# UI 구성요소
# -----------------------------
def render_header() -> None:
    """앱 헤더와 설명."""
    st.title("📝 간단한 할 일 관리")
    st.caption("Streamlit 세션 상태만으로 동작하는 Todo 앱")


def render_input_form() -> None:
    """상단 입력 폼: 제목, 설명, 우선순위, 기한 입력 후 작업 추가."""
    with st.form("add_form", clear_on_submit=True):
        st.subheader("작업 추가")
        title = st.text_input("제목", placeholder="무엇을 하시겠어요?", key="input_title")
        description = st.text_area("설명 (선택)", placeholder="세부 내용을 입력하세요", key="input_desc", height=80)
        cols = st.columns([1, 1])
        with cols[0]:
            priority = st.selectbox("우선순위", PRIORITY_LABELS, index=1, key="input_priority")
        with cols[1]:
            due = st.date_input("기한 (선택)", value=None, format="YYYY-MM-DD", key="input_due")

        submitted = st.form_submit_button("➕ 추가", use_container_width=True)
        if submitted:
            if not title.strip():
                st.warning("제목은 비워둘 수 없습니다.")
            else:
                add_todo(title, description or "", priority, due if due else None)
                st.success("작업이 추가되었습니다.")


def render_toolbar() -> None:
    """검색, 필터, 정렬을 제공하는 도구막대."""
    st.subheader("검색 · 필터 · 정렬")
    search = st.text_input("검색 (제목)", value=st.session_state.ui["search"], placeholder="검색어를 입력하세요", key="search_box")
    st.session_state.ui["search"] = search

    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        st.session_state.ui["filter"] = st.radio(
            "상태",
            options=["전체", "진행중", "완료"],
            index=["전체", "진행중", "완료"].index(st.session_state.ui["filter"]),
            horizontal=True,
        )
    with col2:
        st.session_state.ui["sort"] = st.selectbox(
            "정렬",
            options=[
                "기한순(오름차순, 우선순위 반영)",
                "우선순위순(높음→낮음, 기한 반영)",
                "생성일순",
            ],
            index=[
                "기한순(오름차순, 우선순위 반영)",
                "우선순위순(높음→낮음, 기한 반영)",
                "생성일순",
            ].index(st.session_state.ui["sort"]),
        )
    with col3:
        if st.button("✅ 완료 항목 일괄 삭제", use_container_width=True):
            clear_completed()
            st.info("완료된 작업을 삭제했습니다.")


def render_counts_and_meta(filtered_tasks: List[Dict]) -> None:
    """작업 수(전체/진행중/완료)와 마지막 저장 시각 표기."""
    total = len(st.session_state.todos)
    active = len([t for t in st.session_state.todos if not t["completed"]])
    done = total - active
    last = st.session_state.last_saved_at or "-"

    c1, c2, c3, c4 = st.columns([1, 1, 1, 2])
    c1.metric("전체", total)
    c2.metric("진행중", active)
    c3.metric("완료", done)
    c4.write(f"마지막 저장: {last}")


def render_task_row(task: Dict) -> None:
    """단일 작업 행 UI: 완료 체크박스, 제목/메타, 수정/삭제."""
    row = st.container(border=True)
    with row:
        top_cols = st.columns([0.15, 0.6, 0.25])

        # 완료 토글
        with top_cols[0]:
            completed = st.checkbox(
                "완료",
                value=task["completed"],
                key=f"chk_{task['id']}",
            )
            if completed != task["completed"]:
                toggle_complete(task["id"], completed)

        # 제목 + 메타 정보
        with top_cols[1]:
            title_display = task["title"] if not task["completed"] else f"~~{task['title']}~~"
            st.markdown(f"**{title_display}**")
            meta_bits = []
            meta_bits.append(f"우선순위: {task['priority']}")
            if task.get("due"):
                meta_bits.append(f"기한: {task['due'].strftime('%Y-%m-%d')}")
            meta_bits.append(f"생성일: {task['created_at'].strftime('%Y-%m-%d %H:%M')}")
            st.caption(" · ".join(meta_bits))
            if task.get("description"):
                st.write(task["description"])  # 간단 표기

        # 액션들 (수정/삭제)
        with top_cols[2]:
            edit_key = f"edit_exp_{task['id']}"
            delete_clicked = st.button("🗑️ 삭제", key=f"del_{task['id']}", use_container_width=True)
            if delete_clicked:
                delete_todo(task["id"])
                st.toast("삭제되었습니다.")
                st.stop()  # 현재 렌더 중단 후 재실행으로 상태 반영

        # 수정 영역 (확장)
        with st.expander("✏️ 수정", expanded=False):
            e_cols = st.columns([1, 1])
            new_title = st.text_input("제목", value=task["title"], key=f"et_{task['id']}")
            new_desc = st.text_area("설명 (선택)", value=task["description"], key=f"ed_{task['id']}")
            with e_cols[0]:
                new_pri = st.selectbox(
                    "우선순위",
                    PRIORITY_LABELS,
                    index=PRIORITY_LABELS.index(task["priority"]),
                    key=f"ep_{task['id']}",
                )
            with e_cols[1]:
                new_due = st.date_input(
                    "기한 (선택)",
                    value=task["due"],
                    format="YYYY-MM-DD",
                    key=f"eu_{task['id']}",
                )
            u_cols = st.columns([1, 1])
            with u_cols[0]:
                if st.button("저장", key=f"save_{task['id']}", use_container_width=True):
                    if not new_title.strip():
                        st.warning("제목은 비워둘 수 없습니다.")
                    else:
                        update_todo(task["id"], new_title, new_desc, new_pri, new_due if new_due else None)
                        st.success("수정 완료")
                        st.experimental_rerun()
            with u_cols[1]:
                if st.button("취소", key=f"cancel_{task['id']}", use_container_width=True):
                    st.experimental_rerun()


def render_task_list() -> None:
    """하단 목록 렌더링: 검색/필터/정렬 반영된 결과 표시."""
    tasks = st.session_state.todos
    tasks = filter_tasks(tasks, st.session_state.ui["filter"])
    tasks = search_tasks(tasks, st.session_state.ui["search"])
    tasks = sort_tasks(tasks, st.session_state.ui["sort"]) if tasks else tasks

    render_counts_and_meta(tasks)

    st.subheader("작업 목록")
    if not tasks:
        st.info("표시할 작업이 없습니다. 상단에서 새 작업을 추가하세요.")
        return

    for t in tasks:
        render_task_row(t)


# -----------------------------
# 메인 엔트리
# -----------------------------
def main() -> None:
    """앱 엔트리포인트."""
    st.set_page_config(page_title="할 일 관리", page_icon="📝", layout="wide")
    initialize_session_state()
    render_header()

    # 페이지 구조: 상단(입력폼) - 중앙(검색/필터/정렬) - 하단(목록)
    render_input_form()
    st.divider()
    render_toolbar()
    st.divider()
    render_task_list()


if __name__ == "__main__":
    main()


