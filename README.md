# DevLink — Developer Portfolio & Link-in-Bio API

A backend API where developers can register, create a public portfolio page, add social links, showcase projects, and receive skill endorsements. Visitors can star projects, click links, and watch live viewer counts.

## Setup

Create a virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in the values.

## Development

Run the development server:

```bash
fastapi dev app/main.py
```

Or with uvicorn:

```bash
uvicorn app.main:app --reload
```

## Production

```bash
fastapi run app.main.py
```

## API Documentation

Visit `/docs` for OpenAPI documentation.

## Testing

```bash
pytest
```