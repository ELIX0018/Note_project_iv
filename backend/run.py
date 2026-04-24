from app import app

if __name__ == '__main__':
    print('=' * 50)
    print('协作备忘录 - 后端服务')
    print('=' * 50)
    print('服务地址: http://localhost:5000')
    print('API文档:')
    print('  - POST /api/register  - 用户注册')
    print('  - POST /api/login     - 用户登录')
    print('  - GET  /api/memos     - 获取备忘录列表')
    print('  - POST /api/memos     - 创建备忘录')
    print('  - PUT  /api/memos/<id> - 更新备忘录')
    print('  - DELETE /api/memos/<id> - 删除备忘录')
    print('  - POST /api/memos/assign - 分派备忘录')
    print('=' * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)
