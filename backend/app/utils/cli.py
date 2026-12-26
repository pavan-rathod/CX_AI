import click


def register_commands(app):
    """Custom `flask <command>` helpers."""

    @app.cli.command("init-local")
    def init_local():
        """Create tables and load demo users, feedback, tickets, KB docs and churn scores."""
        from app import db
        from app.utils.seeder import has_users, seed_demo_data

        db.create_all()
        if has_users():
            click.echo("Database already has data - skipping seed (use `flask seed-db --force` to add more feedback).")
        else:
            seed_demo_data()
            click.echo("Demo data seeded. Log in with customer@demo.cx / agent@demo.cx / executive@demo.cx ... (password Demo@1234)")

    @app.cli.command("create-db")
    def create_db():
        """Create all database tables."""
        from app import db
        db.create_all()
        click.echo("Database tables created.")

    @app.cli.command("drop-db")
    @click.confirmation_option(prompt="Are you sure you want to drop all tables?")
    def drop_db():
        """Drop all database tables."""
        from app import db
        db.drop_all()
        click.echo("Database tables dropped.")

    @app.cli.command("seed-db")
    @click.option("--force", is_flag=True, help="Add another batch of feedback even if data already exists.")
    def seed_db(force):
        """Fill the database with demo data."""
        from app.utils.seeder import seed_demo_data
        seed_demo_data(force=force)
        click.echo("Demo data seeded.")

    @app.cli.command("predict-churn")
    def predict_churn():
        """Recompute heuristic churn-risk scores for every customer."""
        from app.models.tenant import Tenant
        from app.services.predictions import compute_churn_scores
        tenant = Tenant.query.filter_by(slug="demo").first()
        preds = compute_churn_scores(tenant.id if tenant else None)
        click.echo(f"Updated churn scores for {len(preds)} customers.")

    @app.cli.command("ingest-kb")
    @click.argument("folder", type=click.Path(exists=True, file_okay=False))
    def ingest_kb(folder):
        """Ingest .txt / .md files from FOLDER into the knowledge base."""
        import hashlib
        import os
        import uuid

        from app import db
        from app.models.knowledge_base import KnowledgeBaseDoc
        from app.models.tenant import Tenant
        from app.services.rag.rag_service import RAGService

        rag = RAGService()
        tenant = Tenant.get_default()
        added = 0
        for name in sorted(os.listdir(folder)):
            if not name.lower().endswith((".txt", ".md")):
                continue
            with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as fh:
                content = fh.read()
            digest = hashlib.sha256(content.encode()).hexdigest()
            if KnowledgeBaseDoc.query.filter_by(content_hash=digest).first():
                continue
            doc_id = str(uuid.uuid4())
            chunks = rag.ingest_document(content, doc_id, "faq")
            db.session.add(KnowledgeBaseDoc(
                tenant_id=tenant.id, doc_id=doc_id, title=os.path.splitext(name)[0],
                doc_type="faq", chunk_count=chunks, content_hash=digest, content=content,
                source_path=os.path.join(folder, name),
            ))
            added += 1
        db.session.commit()
        click.echo(f"Ingested {added} documents.")
