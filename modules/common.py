"""Shared teaching blocks used by every page.

Each page follows the same order: a label that says whether the data is
fictional or real, a title that states a finding, the business question,
the method in plain English, the analysis, then what to say in a presentation.
"""

ACCENT = "#7a1f2b"


def kicker(st, text: str) -> None:
    """Small label above the title, e.g. 'GEA · FICTIONAL DATA'."""
    st.markdown(
        f"<p style='color:{ACCENT};margin-bottom:0;font-size:0.9rem;letter-spacing:0.05em'>{text}</p>",
        unsafe_allow_html=True,
    )


def lesson(st, question: str, method: str) -> None:
    """Business question and method, in one short paragraph each."""
    st.markdown(f"**Business question.** {question}")
    st.markdown(f"**Method.** {method}")


def present(st, points: list[str], title: str = "What to say in your presentation") -> None:
    """Closing block: numbered prompts for the student's presentation."""
    st.divider()
    st.subheader(title)
    st.markdown("\n".join(f"{i}. {p}" for i, p in enumerate(points, 1)))
