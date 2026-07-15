from celery_app import app


@app.task
def say_hello():
    return "Hello from a regular Celery task"


@app.task
def add(left, right):
    return left + right


@app.task
def build_user_card(name, age=None, city="unknown"):
    return {
        "name": name,
        "age": age,
        "city": city,
        "description": f"{name} from {city}",
    }


@app.task(name="training.tasks.multiply_numbers")
def multiply(left, right):
    return left * right


@app.task(bind=True)
def inspect_request(self, value):
    return {
        "task_id": self.request.id,
        "task_name": self.name,
        "args": self.request.args,
        "kwargs": self.request.kwargs,
        "retries": self.request.retries,
        "value": value,
    }


@app.task(bind=True, max_retries=3, default_retry_delay=1)
def safe_divide(self, numerator, denominator):
    if denominator == 0:
        return {
            "task_id": self.request.id,
            "status": "skipped",
            "reason": "division by zero",
        }

    return {
        "task_id": self.request.id,
        "result": numerator / denominator,
    }
