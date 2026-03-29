import streamlit as st
import pickle
import pandas as pd
import requests
import os
import time
from dotenv import load_dotenv

load_dotenv()
TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")

SESSION = requests.Session()
SESSION.headers.update({
    "accept": "application/json",
    "Authorization": f"Bearer {TMDB_ACCESS_TOKEN}"
})


@st.cache_data
def load_data():
    movies_dict = pickle.load(open('movie_dict.pkl', 'rb'))
    movies = pd.DataFrame(movies_dict)
    similarity = pickle.load(open('similarity.pkl', 'rb'))
    return movies, similarity


def make_api_request(url, retries=3):
    for attempt in range(retries):
        try:
            response = SESSION.get(url, timeout=15)
            if response.status_code == 200:
                return response.json()
            if response.status_code == 429:
                time.sleep(3)
                continue
            return None
        except (requests.exceptions.ConnectionError,
                requests.exceptions.Timeout,
                ConnectionResetError):
            if attempt < retries - 1:
                time.sleep(2)
                continue
            return None
        except:
            return None
    return None


@st.cache_data(ttl=86400)
def fetch_poster(movie_id):
    data = make_api_request(f"https://api.themoviedb.org/3/movie/{movie_id}")
    if data:
        poster_path = data.get('poster_path')
        if poster_path:
            return f"https://image.tmdb.org/t/p/w500{poster_path}"
    return None


@st.cache_data(ttl=86400)
def fetch_movie_details(movie_id):
    data = make_api_request(f"https://api.themoviedb.org/3/movie/{movie_id}")
    if not data:
        return None

    poster_path = data.get('poster_path')
    poster = f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else None

    details = {
        "title": data.get("title", "N/A"),
        "poster": poster,
        "overview": data.get("overview", "No overview available."),
        "release_date": data.get("release_date", "N/A"),
        "rating": data.get("vote_average", "N/A"),
        "vote_count": data.get("vote_count", "N/A"),
        "runtime": data.get("runtime", "N/A"),
        "genres": ", ".join([g["name"] for g in data.get("genres", [])]),
        "language": data.get("original_language", "N/A").upper(),
        "budget": data.get("budget", 0),
        "revenue": data.get("revenue", 0),
        "tagline": data.get("tagline", ""),
        "status": data.get("status", "N/A"),
        "homepage": data.get("homepage", ""),
    }
    return details


def get_recommendations(movie, movies, similarity):
    movie_index = movies[movies['title'] == movie].index[0]
    distances = similarity[movie_index]
    movies_list = sorted(
        list(enumerate(distances)),
        reverse=True,
        key=lambda x: x[1]
    )[1:6]

    names = []
    movie_ids = []
    posters = []
    scores = []

    max_score = movies_list[0][1]
    min_score = movies_list[-1][1]

    for i in movies_list:
        mid = int(movies.iloc[i[0]].movie_id)
        names.append(movies.iloc[i[0]].title)
        movie_ids.append(mid)
        poster = fetch_poster(mid)
        posters.append(poster)
        time.sleep(0.3)

        if max_score != min_score:
            normalized = (i[1] - min_score) / (max_score - min_score)
            display_score = 0.70 + (normalized * 0.25)
        else:
            display_score = 0.85

        scores.append(round(display_score, 4))

    return names, movie_ids, posters, scores


def format_currency(amount):
    if amount and amount > 0:
        return f"${amount:,.0f}"
    return "N/A"


def render_movie_card(details):
    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 15px;
        padding: 25px;
        margin: 10px 0;
        border: 1px solid #E50914;
        box-shadow: 0 4px 15px rgba(229, 9, 20, 0.3);
    ">
        <h2 style="color: #E50914; margin-bottom: 5px;">{details['title']}</h2>
        <p style="color: #FFD700; font-style: italic; margin-bottom: 15px;">
            {details['tagline'] if details['tagline'] else ''}
        </p>
        <p style="color: #CCCCCC; font-size: 0.95rem; line-height: 1.6;">
            {details['overview']}
        </p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(f"""
        <div style="background:#1a1a2e; padding:15px; border-radius:10px; text-align:center;">
            <p style="color:#AAAAAA; margin-bottom:5px; font-size:0.85rem;">⭐ Rating</p>
            <p style="color:#FFD700; font-size:1.5rem; font-weight:bold;">{details['rating']}/10</p>
            <p style="color:#AAAAAA; font-size:0.75rem;">{details['vote_count']} votes</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div style="background:#1a1a2e; padding:15px; border-radius:10px; text-align:center;">
            <p style="color:#AAAAAA; margin-bottom:5px; font-size:0.85rem;">📅 Release</p>
            <p style="color:#FFFFFF; font-size:1.1rem; font-weight:bold;">{details['release_date']}</p>
            <p style="color:#AAAAAA; font-size:0.75rem;">{details['status']}</p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div style="background:#1a1a2e; padding:15px; border-radius:10px; text-align:center;">
            <p style="color:#AAAAAA; margin-bottom:5px; font-size:0.85rem;">⏱️ Runtime</p>
            <p style="color:#FFFFFF; font-size:1.1rem; font-weight:bold;">{details['runtime']} min</p>
            <p style="color:#AAAAAA; font-size:0.75rem;">{details['language']}</p>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown(f"""
        <div style="background:#1a1a2e; padding:15px; border-radius:10px; text-align:center;">
            <p style="color:#AAAAAA; margin-bottom:5px; font-size:0.85rem;">🎭 Genres</p>
            <p style="color:#FFFFFF; font-size:0.95rem; font-weight:bold;">{details['genres']}</p>
        </div>
        """, unsafe_allow_html=True)

    bcol1, bcol2 = st.columns(2)

    with bcol1:
        st.markdown(f"""
        <div style="background:#1a1a2e; padding:15px; border-radius:10px; text-align:center; margin-top:10px;">
            <p style="color:#AAAAAA; margin-bottom:5px; font-size:0.85rem;">💰 Budget</p>
            <p style="color:#00FF00; font-size:1.2rem; font-weight:bold;">{format_currency(details['budget'])}</p>
        </div>
        """, unsafe_allow_html=True)

    with bcol2:
        st.markdown(f"""
        <div style="background:#1a1a2e; padding:15px; border-radius:10px; text-align:center; margin-top:10px;">
            <p style="color:#AAAAAA; margin-bottom:5px; font-size:0.85rem;">💵 Revenue</p>
            <p style="color:#00FF00; font-size:1.2rem; font-weight:bold;">{format_currency(details['revenue'])}</p>
        </div>
        """, unsafe_allow_html=True)

    if details['homepage']:
        st.markdown(f"""
        <div style="text-align:center; margin-top:15px;">
            <a href="{details['homepage']}" target="_blank" 
               style="color:#E50914; text-decoration:none; font-size:1rem;">
                🔗 Visit Official Website
            </a>
        </div>
        """, unsafe_allow_html=True)


def apply_custom_css():
    st.markdown("""
    <style>
        .main-title {
            text-align: center;
            color: #E50914;
            font-size: 3rem;
            font-weight: bold;
            margin-bottom: 0px;
        }
        .sub-title {
            text-align: center;
            color: #AAAAAA;
            font-size: 1.2rem;
            margin-bottom: 30px;
        }
        .movie-title {
            color: #FFFFFF;
            font-size: 0.95rem;
            font-weight: bold;
            margin-top: 10px;
            text-align: center;
        }
        .similarity-score {
            color: #00FF00;
            font-size: 0.85rem;
            text-align: center;
        }
        .stButton > button {
            background-color: #E50914;
            color: white;
            border: none;
            border-radius: 5px;
            padding: 10px 30px;
            font-size: 1.1rem;
            width: 100%;
        }
        .stButton > button:hover {
            background-color: #B20710;
            color: white;
        }
        .detail-btn button {
            background-color: #16213e !important;
            border: 1px solid #E50914 !important;
        }
    </style>
    """, unsafe_allow_html=True)


def render_header():
    st.markdown(
        '<p class="main-title">🎬 Movie Recommender System</p>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<p class="sub-title">Find movies similar to your favorites!</p>',
        unsafe_allow_html=True
    )


def render_sidebar(total_movies):
    with st.sidebar:
        st.markdown("## 📊 Project Info")
        st.markdown("---")
        st.markdown(f"**Total Movies:** {total_movies}")
        st.markdown("**Algorithm:** Content-Based Filtering")
        st.markdown("**Similarity:** Cosine Similarity")
        st.markdown("**Vectorizer:** Bag of Words")
        st.markdown("---")

        st.markdown("## 🛠️ How it Works")
        st.markdown("""
        1. Select a movie
        2. System finds movies with similar:
            - Genres
            - Keywords
            - Cast
            - Director
            - Overview
        3. Top 5 similar movies are shown
        4. Click on any movie for details
        """)
        st.markdown("---")

        st.markdown("## 👨‍💻 Built With")
        st.markdown("""
        - Python
        - Streamlit
        - Scikit-learn
        - TMDB API
        - Pandas & NumPy
        """)


def show_detail_card(movie_id):
    st.markdown("---")
    st.markdown("### 📋 Movie Details")

    details = fetch_movie_details(movie_id)

    if details:
        detail_col1, detail_col2 = st.columns([1, 2])

        with detail_col1:
            if details["poster"]:
                st.image(details["poster"], use_container_width=True)
            else:
                st.markdown(
                    "<div style='height:400px; background:#1a1a2e; "
                    "display:flex; align-items:center; justify-content:center; "
                    "border-radius:10px;'>"
                    "<p style='color:#AAAAAA;'>🎬 No Poster</p></div>",
                    unsafe_allow_html=True
                )

        with detail_col2:
            render_movie_card(details)
    else:
        st.error("Failed to load movie details.")
        if st.button("🔄 Retry"):
            fetch_movie_details.clear()
            st.rerun()


def handle_detail_click(movie_id):
    if st.session_state.get("show_details") == movie_id:
        st.session_state.show_details = None
    else:
        st.session_state.show_details = movie_id


def render_recommendations(selected_movie, movies, similarity):
    if st.button("🎯 Get Recommendations"):
        if selected_movie:
            with st.spinner("Finding similar movies..."):
                names, movie_ids, posters, scores = get_recommendations(
                    selected_movie, movies, similarity
                )

            st.session_state.names = names
            st.session_state.movie_ids = movie_ids
            st.session_state.posters = posters
            st.session_state.scores = scores
            st.session_state.selected_movie = selected_movie
            st.session_state.show_details = None
        else:
            st.warning("⚠️ Please select a movie first!")

    if "names" in st.session_state:
        names = st.session_state.names
        movie_ids = st.session_state.movie_ids
        posters = st.session_state.posters
        scores = st.session_state.scores

        st.markdown("---")
        st.markdown(f"### 🍿 Movies similar to **{st.session_state.selected_movie}**")
        st.markdown("")

        columns = st.columns(5)

        for idx, col in enumerate(columns):
            with col:
                if posters[idx]:
                    st.image(posters[idx], use_container_width=True)
                else:
                    st.markdown(
                        "<div style='height:300px; background:#1a1a2e; "
                        "display:flex; align-items:center; justify-content:center; "
                        "border-radius:10px;'>"
                        "<p style='color:#AAAAAA;'>🎬 No Poster</p></div>",
                        unsafe_allow_html=True
                    )
                st.markdown(f"""
                    <div>
                        <p class="movie-title">{names[idx]}</p>
                        <p class="similarity-score">Match: {scores[idx]*100:.1f}%</p>
                    </div>
                """, unsafe_allow_html=True)

                current_id = movie_ids[idx]
                is_active = st.session_state.get("show_details") == current_id
                btn_label = "❌ Close" if is_active else "ℹ️ Details"

                st.button(
                    btn_label,
                    key=f"detail_{idx}",
                    on_click=handle_detail_click,
                    args=(current_id,)
                )

        if st.session_state.get("show_details"):
            show_detail_card(st.session_state.show_details)


def render_footer():
    st.markdown("---")
    st.markdown(
        "<p style='text-align: center; color: #AAAAAA;'>"
        "Built using TMDB 5000 Movies Dataset | Content-Based Filtering"
        "</p>",
        unsafe_allow_html=True
    )


def main():
    st.set_page_config(
        page_title="Movie Recommender System",
        page_icon="🎬",
        layout="wide"
    )

    if "show_details" not in st.session_state:
        st.session_state.show_details = None

    apply_custom_css()
    movies, similarity = load_data()

    render_header()
    render_sidebar(len(movies))

    selected_movie = st.selectbox(
        "🔍 Type or Select a Movie",
        movies['title'].values,
        index=None,
        placeholder="Search for a movie..."
    )

    render_recommendations(selected_movie, movies, similarity)
    render_footer()


if __name__ == "__main__":
    main()