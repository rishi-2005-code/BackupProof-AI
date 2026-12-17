"""AWS Lambda adapter for the same restricted hosted application as Vercel."""
from mangum import Mangum
from app import app
handler = Mangum(app, lifespan="off")
