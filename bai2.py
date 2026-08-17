# PHÁT HIỆN LỖI
# Lỗi 1:
# Trong require_admin():
# if current_user["role"] == "admin" or current_user["is_active"]
# Chỉ cần tài khoản active là được đi tiếp nên user vẫn xóa được khóa học.
# Test:
# DELETE /admin/courses/1
# Token: user-token
# Mong đợi: 403 Forbidden
# Thực tế: 200 OK

# Lỗi 2:
# Middleware yêu cầu Authorization với mọi request.
# Vì vậy endpoint /health cũng bị chặn.
# Test:
# GET /health
# Mong đợi: 200 OK
# Thực tế: 401 Unauthorized

# Lỗi 3:
# Middleware chặn cả request OPTIONS nên CORS preflight thất bại.
# Test:
# OPTIONS /courses
# Origin: http://localhost:5173
# Mong đợi: Cho phép request
# Thực tế: 401 Unauthorized

# SỬA CODE

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

TOKENS = {
    "admin-token": {
        "username": "admin01",
        "role": "admin",
        "is_active": True,
    },
    "user-token": {
        "username": "student01",
        "role": "user",
        "is_active": True,
    },
    "locked-token": {
        "username": "locked01",
        "role": "user",
        "is_active": False,
    },
}


@app.middleware("http")
async def authentication_middleware(request, call_next):
    if request.url.path == "/health" or request.method == "OPTIONS":
        response = await call_next(request)
        response.headers["X-System-Name"] = "Learning Management System"
        return response
    if "authorization" not in request.headers:
        return JSONResponse(
            status_code=401,
            content={"detail": "Authorization header is required"},
        )
    response = await call_next(request)
    response.headers["X-System-Name"] = "Learning Management System"
    return response

def get_current_user(token: str = Depends(oauth2_scheme)):
    user = TOKENS.get(token)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid token",
        )
    if not user["is_active"]:
        raise HTTPException(
            status_code=403,
            detail="User is inactive",
        )
    return user

def require_admin(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin permission required",
        )
    return current_user

@app.get("/health")
def health_check():
    return {"status": "UP"}

@app.get("/courses")
def get_courses(current_user: dict = Depends(get_current_user)):
    return {
        "items": [
            {"id": 1, "name": "FastAPI Basic"},
            {"id": 2, "name": "FastAPI Security"},
        ]
    }

@app.delete("/admin/courses/{course_id}")
def delete_course(course_id: int,current_user: dict = Depends(require_admin),):
    return {"message": f"Course {course_id} has been deleted","deleted_by": current_user["username"]}