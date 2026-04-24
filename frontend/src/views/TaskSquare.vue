<template>
  <div class="task-square-container">
    <el-header class="header">
      <div class="header-left">
        <h2 class="app-title">任务广场</h2>
        <el-button type="primary" link @click="goToMemo">
          <el-icon><ArrowLeft /></el-icon>
          返回备忘录
        </el-button>
      </div>
      <div class="header-right">
        <div class="user-info">
          <el-icon class="user-icon"><User /></el-icon>
          <span class="username">{{ userStore.user?.username }}</span>
          <el-tag type="info" size="small">ID: {{ userStore.user?.id }}</el-tag>
          <el-tag
            :type="getLevelTagType(userStore.user?.level)"
            size="small"
            class="level-tag"
            @click="openLevelProgressDialog"
          >
            <el-icon class="level-icon"><Trophy /></el-icon>
            Lv.{{ userStore.user?.level || 1 }}
            <span class="exp-text">({{ userStore.user?.experience || 0 }}/{{ userStore.user?.level_up_exp || 0 }})</span>
            <el-icon v-if="userStore.user?.can_level_up" class="can-upgrade-icon"><ArrowUp /></el-icon>
          </el-tag>
          <el-tag
            v-if="userStore.user?.is_admin"
            type="warning"
            size="small"
            class="admin-tag"
            @click="goToAdmin"
          >
            <el-icon><Setting /></el-icon>
            站点管理
          </el-tag>
        </div>
        <el-button type="danger" plain @click="handleLogout">退出登录</el-button>
      </div>
    </el-header>

    <el-main class="main">
      <div class="action-bar">
        <el-button type="primary" @click="openCreateDialog">
          <el-icon><Plus /></el-icon>
          发布任务
        </el-button>
        <el-button type="default" @click="loadTasks">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>

      <div class="task-stats" v-if="unacceptedCount > 0">
        <el-alert
          :title="`当前共有 ${unacceptedCount} 个任务待领取`"
          type="info"
          show-icon
          :closable="false"
        >
        </el-alert>
      </div>

      <div class="task-grid" v-loading="loading">
        <el-empty
          v-if="tasks.length === 0 && !loading"
          description="暂无任务，点击上方按钮发布"
        ></el-empty>

        <div
          v-for="task in tasks"
          :key="task.id"
          class="task-card"
          :class="{
            'is-accepted': task.is_accepted,
            'is-my-published': task.is_publisher
          }"
        >
          <el-tag
            v-if="task.is_long_unclaimed"
            type="danger"
            size="small"
            effect="dark"
            class="long-unclaimed-badge"
          >
            长时间未领取
          </el-tag>
          <div class="card-header">
            <div class="card-title">
              <el-tag :type="getUrgencyType(task.urgency)" size="small">
                {{ task.urgency }}
              </el-tag>
              <span class="title-text">{{ task.title }}</span>
              <el-tag v-if="task.is_accepted" type="success" size="small" effect="plain">
                已被领取
              </el-tag>
            </div>
          </div>

          <div class="card-body">
            <p class="card-description" v-if="task.description">
              {{ task.description }}
            </p>
            <div class="card-info">
              <div class="info-item">
                <el-icon><Timer /></el-icon>
                <span>{{ formatDate(task.start_time) }} - {{ formatDate(task.end_time) }}</span>
              </div>
              <div class="info-item">
                <el-icon><Collection /></el-icon>
                <span>{{ task.event_type }}</span>
              </div>
              <div class="info-item">
                <el-icon><User /></el-icon>
                <span>发布者: {{ task.publisher_name }}</span>
              </div>
              <div class="info-item" v-if="task.is_accepted">
                <el-icon><Check /></el-icon>
                <span>领取者: {{ task.accepter_name }}</span>
              </div>
              <div class="info-item">
                <el-tag :type="getLevelTagType(task.required_level)" size="small">
                  要求等级: {{ task.required_level }}级
                </el-tag>
              </div>
              <div class="info-item">
                <el-icon><Calendar /></el-icon>
                <span>发布于 {{ formatDate(task.created_at) }}</span>
              </div>
            </div>
          </div>

          <div class="card-footer">
            <template v-if="!task.is_accepted">
              <el-button
                v-if="task.is_publisher"
                type="info"
                size="small"
                disabled
              >
                您发布的任务
              </el-button>
              <el-button
                v-else-if="task.can_accept"
                type="success"
                size="small"
                @click="handleAcceptTask(task)"
              >
                <el-icon><Check /></el-icon>
                领取任务
              </el-button>
              <el-button
                v-else
                type="warning"
                size="small"
                disabled
              >
                等级不足
              </el-button>
            </template>
            <template v-else>
              <el-button type="success" size="small" disabled>
                已被领取
              </el-button>
            </template>
          </div>
        </div>
      </div>
    </el-main>

    <el-dialog
      v-model="createDialogVisible"
      title="发布任务"
      width="500px"
      @close="resetForm"
    >
      <el-form
        ref="taskFormRef"
        :model="taskForm"
        :rules="taskRules"
        label-width="100px"
      >
        <el-form-item label="任务标题" prop="title">
          <el-input v-model="taskForm.title" placeholder="请输入任务标题" />
        </el-form-item>
        <el-form-item label="任务描述">
          <el-input
            v-model="taskForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入描述（可选）"
          />
        </el-form-item>
        <el-form-item label="事件类型" prop="event_type">
          <el-select v-model="taskForm.event_type" placeholder="请选择事件类型" style="width: 100%">
            <el-option label="工作" value="工作" />
            <el-option label="生活" value="生活" />
            <el-option label="学习" value="学习" />
            <el-option label="会议" value="会议" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始时间" prop="start_time">
          <el-date-picker
            v-model="taskForm.start_time"
            type="datetime"
            placeholder="选择开始时间"
            style="width: 100%"
            :disabled-date="disabledDate"
          />
        </el-form-item>
        <el-form-item label="结束时间" prop="end_time">
          <el-date-picker
            v-model="taskForm.end_time"
            type="datetime"
            placeholder="选择结束时间"
            style="width: 100%"
            :disabled-date="disabledDate"
          />
        </el-form-item>
        <el-form-item label="紧急程度" prop="urgency">
          <el-radio-group v-model="taskForm.urgency">
            <el-radio-button label="紧急"></el-radio-button>
            <el-radio-button label="高"></el-radio-button>
            <el-radio-button label="普通"></el-radio-button>
            <el-radio-button label="低"></el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="要求等级" prop="required_level">
          <el-select v-model="taskForm.required_level" placeholder="请选择要求等级" style="width: 100%">
            <el-option label="1级 - 所有人可接" :value="1" />
            <el-option label="2级" :value="2" />
            <el-option label="3级" :value="3" />
            <el-option label="4级" :value="4" />
            <el-option label="5级 - 最高等级" :value="5" />
          </el-select>
          <div class="form-tip">
            只有等级大于等于该等级的用户才能领取此任务
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handlePublishTask" :loading="publishing">发布</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const publishing = ref(false)
const tasks = ref([])
const createDialogVisible = ref(false)
const taskFormRef = ref(null)

const taskForm = reactive({
  title: '',
  description: '',
  event_type: '工作',
  start_time: null,
  end_time: null,
  urgency: '普通',
  required_level: 1
})

const taskRules = {
  title: [
    { required: true, message: '请输入任务标题', trigger: 'blur' }
  ],
  event_type: [
    { required: true, message: '请选择事件类型', trigger: 'change' }
  ],
  start_time: [
    { required: true, message: '请选择开始时间', trigger: 'change' }
  ],
  end_time: [
    { required: true, message: '请选择结束时间', trigger: 'change' }
  ],
  required_level: [
    { required: true, message: '请选择要求等级', trigger: 'change' }
  ]
}

const unacceptedCount = computed(() => {
  return tasks.value.filter(task => !task.is_accepted).length
})

const getUrgencyType = (urgency) => {
  const types = {
    '紧急': 'danger',
    '高': 'warning',
    '普通': 'info',
    '低': 'success'
  }
  return types[urgency] || 'info'
}

const getLevelTagType = (level) => {
  if (!level) return 'info'
  const types = {
    1: 'info',
    2: 'success',
    3: 'warning',
    4: 'danger',
    5: 'danger'
  }
  return types[level] || 'info'
}

const formatDate = (dateStr) => {
  return dayjs(dateStr).format('YYYY-MM-DD HH:mm')
}

const disabledDate = (time) => {
  return time.getTime() < Date.now() - 8.64e7
}

const loadTasks = async () => {
  loading.value = true
  try {
    const result = await userStore.getTasks()
    tasks.value = result.tasks
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '加载任务失败')
  } finally {
    loading.value = false
  }
}

const openCreateDialog = () => {
  resetForm()
  createDialogVisible.value = true
}

const resetForm = () => {
  taskForm.title = ''
  taskForm.description = ''
  taskForm.event_type = '工作'
  taskForm.start_time = null
  taskForm.end_time = null
  taskForm.urgency = '普通'
  taskForm.required_level = 1
  taskFormRef.value?.resetFields()
}

const handlePublishTask = async () => {
  const valid = await taskFormRef.value.validate().catch(() => false)
  if (!valid) return

  publishing.value = true
  try {
    const taskData = {
      title: taskForm.title,
      description: taskForm.description,
      event_type: taskForm.event_type,
      start_time: dayjs(taskForm.start_time).toISOString(),
      end_time: dayjs(taskForm.end_time).toISOString(),
      urgency: taskForm.urgency,
      required_level: taskForm.required_level
    }

    await userStore.createTask(taskData)
    ElMessage.success('任务发布成功')
    createDialogVisible.value = false
    loadTasks()
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '发布失败')
  } finally {
    publishing.value = false
  }
}

const handleAcceptTask = async (task) => {
  try {
    await ElMessageBox.confirm(
      `确定要领取任务"${task.title}"吗？领取后会添加到您的备忘录中。`,
      '确认领取',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'info'
      }
    )

    await userStore.acceptTask(task.id)
    ElMessage.success('任务已领取并添加到备忘录')
    loadTasks()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.message || '领取任务失败')
    }
  }
}

const goToMemo = () => {
  router.push('/memo')
}

const goToAdmin = () => {
  router.push('/admin')
}

const openLevelProgressDialog = () => {
  router.push('/memo')
}

const refreshCurrentUser = async () => {
  try {
    const userData = await userStore.getCurrentUser()
    userStore.updateUserInStore(userData)
  } catch (error) {
    console.error('刷新用户信息失败:', error)
  }
}

const handleLogout = () => {
  ElMessageBox.confirm('确定要退出登录吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    userStore.logout()
    router.push('/login')
    ElMessage.success('已退出登录')
  }).catch(() => {})
}

onMounted(() => {
  loadTasks()
  refreshCurrentUser()
})
</script>

<style scoped>
.task-square-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  height: 50px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 15px;
}

.app-title {
  color: #fff;
  font-size: 20px;
  margin: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 15px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #fff;
  font-size: 13px;
}

.user-icon {
  font-size: 18px;
}

.main {
  flex: 1;
  background: #f5f7fa;
  padding: 20px 30px;
}

.action-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.task-stats {
  margin-bottom: 20px;
}

.task-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
  gap: 20px;
}

.task-card {
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  transition: all 0.3s ease;
  border: 2px solid transparent;
  position: relative;
}

.task-card:hover {
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.task-card.is-accepted {
  opacity: 0.7;
}

.task-card.is-my-published {
  border-left: 4px solid #409eff;
}

.long-unclaimed-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 10;
}

.card-header {
  padding: 16px 20px;
  border-bottom: 1px solid #f0f0f0;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.title-text {
  font-weight: 600;
  font-size: 16px;
  color: #333;
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-body {
  padding: 16px 20px;
}

.card-description {
  color: #666;
  font-size: 14px;
  line-height: 1.6;
  margin-bottom: 12px;
  word-break: break-word;
}

.card-info {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #909399;
}

.card-footer {
  padding: 12px 20px 16px;
  border-top: 1px solid #f0f0f0;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 6px;
}

.level-tag {
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  transition: all 0.2s ease;
}

.level-tag:hover {
  transform: scale(1.05);
}

.level-icon {
  font-size: 12px;
}

.exp-text {
  font-size: 10px;
  opacity: 0.9;
}

.can-upgrade-icon {
  color: #67c23a;
  animation: bounce 1s infinite;
}

@keyframes bounce {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-3px);
  }
}

.admin-tag {
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  transition: all 0.2s ease;
}

.admin-tag:hover {
  transform: scale(1.05);
}
</style>
