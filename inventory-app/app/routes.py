from flask import Blueprint, jsonify, request

from app import db
from app.models import Movie

movies_bp = Blueprint("movies", __name__)


@movies_bp.get("/api/movies")
def get_movies():
    title = request.args.get("title")

    query = Movie.query
    if title:
        query = query.filter(Movie.title.ilike(f"%{title}%"))

    movies = [movie.to_dict() for movie in query.order_by(Movie.id.asc()).all()]
    return jsonify(movies), 200


@movies_bp.post("/api/movies")
def create_movie():
    payload = request.get_json(silent=True) or {}
    title = payload.get("title")
    description = payload.get("description")

    if not title or not description:
        return jsonify({"error": "title and description are required"}), 400

    movie = Movie(title=title, description=description)
    db.session.add(movie)
    db.session.commit()

    return jsonify(movie.to_dict()), 200


@movies_bp.delete("/api/movies")
def delete_movies():
    count = Movie.query.delete()
    db.session.commit()
    return jsonify({"message": f"Deleted {count} movies"}), 200


@movies_bp.get("/api/movies/<int:movie_id>")
def get_movie(movie_id):
    movie = Movie.query.get(movie_id)
    if movie is None:
        return jsonify({"error": "movie not found"}), 404

    return jsonify(movie.to_dict()), 200


@movies_bp.put("/api/movies/<int:movie_id>")
def update_movie(movie_id):
    movie = Movie.query.get(movie_id)
    if movie is None:
        return jsonify({"error": "movie not found"}), 404

    payload = request.get_json(silent=True) or {}
    title = payload.get("title")
    description = payload.get("description")

    if not title or not description:
        return jsonify({"error": "title and description are required"}), 400

    movie.title = title
    movie.description = description
    db.session.commit()

    return jsonify(movie.to_dict()), 200


@movies_bp.delete("/api/movies/<int:movie_id>")
def delete_movie(movie_id):
    movie = Movie.query.get(movie_id)
    if movie is None:
        return jsonify({"error": "movie not found"}), 404

    db.session.delete(movie)
    db.session.commit()

    return jsonify({"message": f"Movie {movie_id} deleted"}), 200
