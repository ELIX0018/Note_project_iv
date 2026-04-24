@echo off
echo ================================================
echo 协作备忘录 - 启动脚本
echo ================================================
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到Python，请先安装Python 3.8+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

where node >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到Node.js，请先安装Node.js 16+
    echo 下载地址: https://nodejs.org/
    pause
    exit /b 1
)

echo [步骤 1/5] 检查Python版本...
python --version
echo.

echo [步骤 2/5] 安装后端依赖...
cd backend
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)

call venv\Scripts\activate.bat
pip install -r requirements.txt -q
cd ..
echo.

echo [步骤 3/5] 安装前端依赖...
cd frontend
if not exist "node_modules" (
    npm install
)
cd ..
echo.

echo [步骤 4/5] 启动后端服务...
cd backend
start "Backend Server" cmd /k "venv\Scripts\activate.bat && python run.py"
cd ..
echo 后端服务已启动: http://localhost:5000
echo.

echo [步骤 5/5] 启动前端服务...
cd frontend
echo 前端服务将启动: http://localhost:8080
echo.
npm run serve
