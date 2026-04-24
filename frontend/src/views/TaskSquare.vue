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

    <el-dialog
      v-model="levelProgressVisible"
      title="等级进度"
      width="500px"
      @close="resetLevelProgress"
    >
      <div class="level-progress-container">
        <div class="current-level-section">
          <div class="level-display">
            <el-avatar :size="80" class="level-avatar" :type="getLevelTagType(userStore.user?.level)">
              <span class="level-number">Lv.{{ userStore.user?.level || 1 }}</span>
            </el-avatar>
          </div>
          <div class="level-info">
            <h3>{{ getLevelTitle(userStore.user?.level) }}</h3>
            <p class="exp-info">
              经验值: <strong>{{ userStore.user?.experience || 0 }}</strong> / {{ userStore.user?.level_up_exp || 0 }}
            </p>
            <el-progress
              :percentage="getExpPercentage()"
              :status="userStore.user?.can_level_up ? 'success' : ''"
              :stroke-width="12"
            ></el-progress>
          </div>
        </div>

        <div class="level-up-section" v-if="userStore.user?.can_level_up">
          <el-alert
            title="恭喜！您已达到升级条件"
            type="success"
            show-icon
            :closable="false"
          >
            <template #default>
              您可以申请升级到 Lv.{{ (userStore.user?.level || 1) + 1 }}
            </template>
            <template #action>
              <el-button
                type="primary"
                size="small"
                @click="handleRequestLevelUp"
                :loading="requestingLevelUp"
                :disabled="hasPendingRequest"
              >
                <el-icon><ArrowUp /></el-icon>
                申请升级
              </el-button>
            </template>
          </el-alert>
          <el-alert
            v-if="hasPendingRequest"
            title="您已有一个待处理的升级申请"
            type="warning"
            show-icon
            :closable="false"
          />
        </div>

        <div class="level-requirements">
          <h4>升级所需经验值</h4>
          <div class="req-list">
            <div class="req-item" v-for="level in 5" :key="level">
              <span class="req-level" :class="{ 'is-current': userStore.user?.level === level }">
                Lv.{{ level }}
              </span>
              <span class="req-arrow">→</span>
              <span class="req-level">
                Lv.{{ level + 1 }}
              </span>
              <span class="req-exp">
                ({{ getLevelRequirement(level) }} 经验)
              </span>
            </div>
          </div>
        </div>

        <div class="history-section">
          <h4>申请历史</h4>
          <div class="history-list" v-loading="loadingHistory">
            <el-empty v-if="levelUpRequests.length === 0 && !loadingHistory" description="暂无申请记录"></el-empty>
            <div
              v-for="req in levelUpRequests"
              :key="req.id"
              class="history-item"
              :class="`status-${req.status}`"
            >
              <div class="history-header">
                <el-tag :type="getRequestTagType(req.status)" size="small">
                  {{ getRequestStatusLabel(req.status) }}
                </el-tag>
                <span class="history-time">{{ formatDate(req.created_at) }}</span>
              </div>
              <div class="history-body">
                <span>Lv.{{ req.current_level }} → Lv.{{ req.requested_level }}</span>
                <span class="history-exp">申请时经验: {{ req.experience_at_request }}</span>
              </div>
              <div v-if="req.status === 'rejected'" class="history-reject">
                <p v-if="req.reject_reason"><strong>拒绝原因:</strong> {{ req.reject_reason }}</p>
                <p v-if="req.exp_deducted > 0"><strong>扣除经验:</strong> {{ req.exp_deducted }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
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

const levelProgressVisible = ref(false)
const requestingLevelUp = ref(false)
const loadingHistory = ref(false)
const levelUpRequests = ref([])

const hasPendingRequest = computed(() => {
  return levelUpRequests.value.some(req => req.status === 'pending')
})

const getLevelTitle = (level) => {
  const titles = {
    1: '新手',
    2: '初级',
    3: '中级',
    4: '高级',
    5: '专家',
    6: '大师'
  }
  const lvl = level || 1
  return titles[lvl] || '新手'
}

const getLevelRequirement = (level) => {
  const requirements = {
    1: 2,
    2: 5,
    3: 10,
    4: 20,
    5: 50
  }
  return requirements[level] || 50
}

const getExpPercentage = () => {
  const user = userStore.user
  if (!user) return 0
  const current = user.experience || 0
  const required = user.level_up_exp || 1
  return Math.min(100, Math.round((current / required) * 100))
}

const getRequestStatusLabel = (status) => {
  const labels = {
    pending: '待处理',
    approved: '已通过',
    rejected: '已拒绝'
  }
  return labels[status] || status
}

const getRequestTagType = (status) => {
  const types = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger'
  }
  return types[status] || 'info'
}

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

const openLevelProgressDialog = async () => {
  levelProgressVisible.value = true
  await refreshCurrentUser()
  await loadLevelUpRequests()
}

const resetLevelProgress = () => {
}

const loadLevelUpRequests = async () => {
  loadingHistory.value = true
  try {
    const result = await userStore.getMyLevelUpRequests()
    levelUpRequests.value = result.requests
  } catch (error) {
    console.error('加载升级申请历史失败:', error)
  } finally {
    loadingHistory.value = false
  }
}

const handleRequestLevelUp = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要申请升级到 Lv.${(userStore.user?.level || 1) + 1} 吗？\n申请提交后需要管理员审核。`,
      '确认申请升级',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'info'
      }
    )

    requestingLevelUp.value = true
    await userStore.requestLevelUp()
    ElMessage.success('升级申请已提交，请等待管理员审核')
    await refreshCurrentUser()
    await loadLevelUpRequests()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.message || '申请失败')
    }
  } finally {
    requestingLevelUp.value = false
  }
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

.level-progress-container {
  padding: 10px 0;
}

.current-level-section {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 20px;
  padding: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
}

.level-display {
  flex-shrink: 0;
}

.level-avatar {
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.2);
  border: 2px solid rgba(255, 255, 255, 0.5);
}

.level-number {
  font-size: 24px;
  font-weight: 700;
  color: #fff;
}

.level-info {
  flex: 1;
  color: #fff;
}

.level-info h3 {
  margin: 0 0 8px 0;
  font-size: 20px;
  color: #fff;
}

.exp-info {
  margin: 0 0 12px 0;
  font-size: 14px;
}

.exp-info strong {
  font-size: 18px;
}

.level-up-section {
  margin-bottom: 20px;
}

.level-requirements {
  margin-bottom: 20px;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 8px;
}

.level-requirements h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.req-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.req-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.req-level {
  font-weight: 600;
  color: #606266;
}

.req-level.is-current {
  color: #409eff;
}

.req-arrow {
  color: #909399;
}

.req-exp {
  color: #909399;
}

.history-section {
  border-top: 1px solid #ebeef5;
  padding-top: 15px;
}

.history-section h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.history-list {
  max-height: 250px;
  overflow-y: auto;
}

.history-item {
  padding: 12px;
  background: #fafafa;
  border-radius: 8px;
  margin-bottom: 10px;
  border-left: 3px solid #dcdfe6;
}

.history-item.status-pending {
  border-left-color: #e6a23c;
  background: #fdf6ec;
}

.history-item.status-approved {
  border-left-color: #67c23a;
  background: #f0f9eb;
}

.history-item.status-rejected {
  border-left-color: #f56c6c;
  background: #fef0f0;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.history-time {
  font-size: 12px;
  color: #909399;
}

.history-body {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 13px;
  color: #606266;
}

.history-exp {
  color: #909399;
  font-size: 12px;
}

.history-reject {
  margin-top: 8px;
  padding: 8px;
  background: rgba(0, 0, 0, 0.05);
  border-radius: 4px;
  font-size: 12px;
  color: #606266;
}

.history-reject p {
  margin: 4px 0;
}
</style>
