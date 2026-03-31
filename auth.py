import streamlit as st


def show_auth_page() -> bool:
    """Render a lightweight login gate and return True once authenticated."""
    if st.session_state.get("authenticated"):
        return True

    st.title("Login")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login", type="primary"):
        if username.strip() and password.strip():
            st.session_state["authenticated"] = True
            st.session_state["username"] = username.strip()
            st.rerun()
        else:
            st.error("Please enter username and password.")

    return False


def logout() -> None:
    """Clear auth session and rerun app."""
    st.session_state.pop("authenticated", None)
    st.session_state.pop("username", None)
    st.rerun()
