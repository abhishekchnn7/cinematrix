from flask import Flask, request, render_template
import pickle
import requests
import os

app = Flask(__name__)

# Load models
movies = pickle.load(open('model/movies_list.pkl', 'rb'))
similarity = pickle.load(open('model/similarity.pkl', 'rb'))

# Cache to reduce API calls
poster_cache = {}

# Use environment variable if available
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "8be6d19df93fb60df8fa642bc7df769e")


def fetch_poster(movie_id):
    """
    Fetch poster from TMDB API.
    Returns full poster URL or None.
    """

    if not movie_id:
        return None

    if movie_id in poster_cache:
        return poster_cache[movie_id]

    url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={TMDB_API_KEY}&language=en-US"

    try:
        response = requests.get(url, timeout=5)

        if response.status_code != 200:
            print(f"TMDB Error {response.status_code} for ID {movie_id}")
            return None

        data = response.json()
        poster_path = data.get('poster_path')

        if poster_path:
            full_path = "https://image.tmdb.org/t/p/w500/" + poster_path
            poster_cache[movie_id] = full_path
            return full_path

        print(f"No poster found for ID {movie_id}")
        return None

    except Exception as e:
        print(f"Request failed for {movie_id}: {e}")
        return None


def get_tmdb_id(movie_row):
    """
    Safely determine which column contains TMDB ID.
    Handles both 'id' and 'movie_id'.
    """

    if 'id' in movie_row and movie_row['id']:
        return movie_row['id']

    if 'movie_id' in movie_row and movie_row['movie_id']:
        return movie_row['movie_id']

    return None


def recommend(movie):
    try:
        index = movies[movies['title'] == movie].index[0]
    except IndexError:
        return [], []

    distances = sorted(
        list(enumerate(similarity[index])),
        reverse=True,
        key=lambda x: x[1]
    )

    recommended_movies_name = []
    recommended_movies_poster = []

    for i in distances[1:6]:
        movie_row = movies.iloc[i[0]]

        movie_id = get_tmdb_id(movie_row)

        print("Movie:", movie_row.get('title'))
        print("TMDB ID Used:", movie_id)
        print("------")

        recommended_movies_name.append(movie_row.get('title'))
        recommended_movies_poster.append(fetch_poster(movie_id))

    return recommended_movies_name, recommended_movies_poster


@app.route('/')
def home():
    return render_template("index.html")


@app.route('/about')
def about():
    return render_template("about.html")


@app.route('/recommendation', methods=['GET', 'POST'])
def recommendation():
    movies_list = movies['title'].values
    status = False

    if request.method == 'POST':
        try:
            selected_movie = request.form.get('movies')

            if selected_movie:
                movies_name, posters = recommend(selected_movie)
                status = True

                return render_template(
                    "prediction.html",
                    movies_name=movies_name,
                    poster=posters,
                    movies_list=movies_list,
                    status=status
                )

        except Exception as e:
            print("Error:", e)
            return render_template(
                "prediction.html",
                error=str(e),
                movies_list=movies_list,
                status=status
            )

    return render_template(
        "prediction.html",
        movies_list=movies_list,
        status=status
    )


if __name__ == '__main__':
    app.run(debug=True)