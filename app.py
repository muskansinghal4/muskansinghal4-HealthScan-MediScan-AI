import os
import logging
from flask import Flask, render_template
from config import Config
from models.database import init_db
from services.rag_service import seed_medical_knowledge

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.secret_key = Config.SECRET_KEY

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs("./chroma_store", exist_ok=True)

    try:
        init_db(app)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

    try:
        seed_medical_knowledge()
        logger.info("Medical knowledge seeded successfully")
    except Exception as e:
        logger.warning(f"RAG seeding failed (non-fatal): {e}")

    from routes.upload import upload_bp
    from routes.analyze import analyze_bp
    from routes.dashboard import dashboard_bp
    from routes.auth import auth_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(analyze_bp)
    app.register_blueprint(dashboard_bp)

    @app.route("/migrate")
    def migrate():
        from models.database import db
        from sqlalchemy import text

        try:
            with app.app_context():
                try:
                    db.session.execute(
                        text("ALTER TABLE patients ADD COLUMN user_id INT")
                    )
                except:
                    pass
                try:
                    db.session.execute(
                        text(
                            "ALTER TABLE patients ADD COLUMN relation VARCHAR(50) DEFAULT 'Self'"
                        )
                    )
                except:
                    pass
                try:
                    db.session.execute(
                        text("ALTER TABLE reports ADD COLUMN report_date DATE")
                    )
                except:
                    pass
                db.session.commit()
                return "Migration done!"
        except Exception as e:
            return f"Migration error: {e}"

    @app.errorhandler(404)
    def not_found(e):
        return render_template("base.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("base.html"), 500

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="127.0.0.1", port=5000)
