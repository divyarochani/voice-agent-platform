from app.tasks.scrape_tasks import celery_app
from app.tasks.call_tasks import process_call_queue
from app.tasks.scrape_tasks import run_scrape

# Make sure app is properly configured
app = celery_app

# Ensure all tasks are imported
print("Celery worker starting with tasks:")
print("- process_call_queue")
print("- run_scrape")

# Run with: python -m celery -A celery_worker worker --loglevel=info --pool=solo
if __name__ == "__main__":
    celery_app.start()
