from fastapi import FastAPI, Query, Request, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
import yt_dlp
import httpx
import time
import os

app = FastAPI()

IP_REQUESTS = {}

def check_rate_limit(ip: str):
    current_time = time.time()
    if ip not in IP_REQUESTS:
        IP_REQUESTS[ip] = []
    IP_REQUESTS[ip] = [t for t in IP_REQUESTS[ip] if current_time - t < 60]
    if len(IP_REQUESTS[ip]) >= 15:
        return False
    IP_REQUESTS[ip].append(current_time)
    return True

@app.get("/", response_class=HTMLResponse)
async def read_index():
    # ????? ??? ??????? ?? ????? ????? ????? ??????
    if os.path.exists("index.html"):
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    return "Error: index.html file not found in folder!"

@app.get("/get_info")
async def get_info(request: Request, url: str = Query(...)):
    user_ip = request.client.host
    if not check_rate_limit(user_ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    try:
        ydl_opts = {
            'quiet': True, 
            'no_warnings': True, 
            'format': 'best', 
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            video_url = info.get('url', '')
            if "tiktok.com" in url and 'formats' in info:
                for f in info['formats']:
                    if f.get('format_id') == 'download_addr-0' or 'nowatermark' in f.get('format_note', '').lower():
                        video_url = f.get('url', video_url)
                        break
            return {"status": "success", "title": info.get('title', 'Video Download Ready'), "video_url": video_url}
    except Exception as e:
        return {"status": "error", "message": "Failed to parse stream URL"}

@app.get("/download_file")
async def d_file(stream_url: str):
    async def video_streamer():
        async with httpx.AsyncClient() as client:
            async with client.stream('GET', stream_url) as response:
                async for chunk in response.aiter_bytes(): yield chunk
    return StreamingResponse(video_streamer(), media_type='video/mp4', headers={'Content-Disposition': 'attachment; filename=downloader_pro.mp4'})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=5000)