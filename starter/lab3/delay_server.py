from fastapi import FastAPI, HTTPException, Request
from pathlib import Path
from fastapi.responses import FileResponse
import asyncio
import uvicorn
import argparse


app = FastAPI()

SITE_DIR = (Path(__file__).resolve().parents[2] / "site").resolve()
DELAY = 0.12


@app.get('/')
@app.get('/index.html')
async def index():
    await asyncio.sleep(DELAY)
    return FileResponse(SITE_DIR / 'index.html')


@app.get('/org/{org_id}.html')
async def org_page(org_id, request: Request):
    await asyncio.sleep(DELAY)
    filename = SITE_DIR / 'org' / f'{org_id}.html'
    if filename.resolve().is_relative_to(SITE_DIR) and filename.exists():
        return FileResponse(filename)
    raise HTTPException(status_code=404, detail='Организация не найдена')


@app.get('/page{page_number}.html')
async def catalog_page(page_number):
    await asyncio.sleep(DELAY)
    filename = SITE_DIR / f'page{page_number}.html'
    if filename.resolve().is_relative_to(SITE_DIR) and filename.exists():
        return FileResponse(filename)
    raise HTTPException(status_code=404, detail='Страница каталога не найдена')


@app.get('/robots.txt')
async def robots_txt():
    await asyncio.sleep(DELAY)
    return FileResponse(SITE_DIR / 'robots.txt')


@app.get('/styles.css')
async def styles_css():
    return FileResponse(SITE_DIR / 'styles.css')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dir', default=str(SITE_DIR))
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--delay', type=float, default=0.12)
    args = parser.parse_args()

    SITE_DIR = Path(args.dir).resolve()
    DELAY = args.delay
    uvicorn.run(app, host='127.0.0.1', port=args.port)
