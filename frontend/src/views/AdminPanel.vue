<template>
  <div class="admin-container">
    <el-header class="header">
      <div class="header-left">
        <h2 class="app-title">站点管理</h2>
        <el-button type="primary" link @click="goToMemo">
          <el-icon><ArrowLeft /></el-icon>
          返回备忘录
        </el-button>
      </div>
      <div class="header-right">
        <div class="user-info">
          <el-icon class="user-icon"><User /></el-icon>
          <span class="username">{{ userStore.user?.username }}</span>
          <el-tag type="warning" size="small">管理员</el-tag>
          <el-tag :type="getLevelTagType(userStore.user?.level)" size="small">
            等级: {{ userStore.user?.level || 1 }}
          </el-tag>
        </div>
        <el-button type="danger" plain @click="handleLogout">退出登录</el-button>
      </div>
    </el-header>

    <el-main class="main">
      <el-tabs v-model="activeTab" class="admin-tabs">
        <el-tab-pane label="用户管理" name="users">
          <div class="content-container">
            <div class="user-list-panel">
              <div class="panel-header">
                <h3>用户列表</h3>
                <el-button type="primary" size="small" @click="loadUsers">
                  <el-icon><Refresh /></el-icon>
                  刷新
                </el-button>
              </div>
              <div class="user-list" v-loading="usersLoading">
                <el-empty v-if="users.length === 0 && !usersLoading" description="暂无用户"></el-empty>
                <div
                  v-for="user in users"
                  :key="user.id"
                  class="user-item"
                  :class="{ 'is-selected': selectedUser?.id === user.id }"
                  @click="selectUser(user)"
                >
                  <el-avatar :size="40" class="user-avatar" :class="{ 'is-admin': user.is_admin }">
                    {{ user.username.charAt(0) }}
                  </el-avatar>
                  <div class="user-info-detail">
                    <div class="user-name-row">
                      <span class="user-name">{{ user.username }}</span>
                      <el-tag v-if="user.is_admin" type="warning" size="small" effect="plain">管理员</el-tag>
                    </div>
                    <div class="user-meta">
                      <el-tag :type="getLevelTagType(user.level)" size="small">Lv.{{ user.level }}</el-tag>
                      <span class="exp-text">经验: {{ user.experience }}/{{ user.level_up_exp }}</span>
                    </div>
                    <span class="user-id">ID: {{ user.id }}</span>
                  </div>
                </div>
              </div>
            </div>

            <div class="user-memos-panel">
              <div class="panel-header">
                <h3 v-if="selectedUser">{{ selectedUser.username }} 的备忘事件</h3>
                <h3 v-else>请选择一个用户查看其备忘事件</h3>
              </div>
              <div class="memo-list" v-loading="memosLoading">
                <el-empty v-if="!selectedUser" description="请从左侧选择一个用户"></el-empty>
                <el-empty v-if="selectedUser && userMemos.length === 0 && !memosLoading" description="该用户暂无备忘事件"></el-empty>
                <div
                  v-for="memo in userMemos"
                  :key="memo.id"
                  class="memo-item"
                  :class="{ 'is-assigned': memo.is_assigned }"
                >
                  <div class="memo-header">
                    <el-tag :type="getUrgencyType(memo.urgency)" size="small">{{ memo.urgency }}</el-tag>
                    <span class="memo-title">{{ memo.title }}</span>
                  </div>
                  <div class="memo-body">
                    <p class="memo-desc" v-if="memo.description">{{ memo.description }}</p>
                    <div class="memo-meta">
                      <span><el-icon><Timer /></el-icon> {{ formatDate(memo.start_time) }} - {{ formatDate(memo.end_time) }}</span>
                      <span><el-icon><Collection /></el-icon> {{ memo.event_type }}</span>
                      <span v-if="memo.is_assigned"><el-icon><Share /></el-icon> 由 {{ memo.assigner_name || '他人' }} 分派</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="升级申请" name="requests">
          <div class="requests-container">
            <div class="requests-header">
              <h3>升级申请列表</h3>
              <el-radio-group v-model="requestFilter" size="small" @change="loadRequests">
                <el-radio-button label="">全部</el-radio-button>
                <el-radio-button label="pending">待处理</el-radio-button>
                <el-radio-button label="approved">已通过</el-radio-button>
                <el-radio-button label="rejected">已拒绝</el-radio-button>
              </el-radio-group>
              <el-button type="primary" size="small" @click="loadRequests">
                <el-icon><Refresh /></el-icon>
                刷新
              </el-button>
            </div>
            <div class="requests-list" v-loading="requestsLoading">
              <el-empty v-if="requests.length === 0 && !requestsLoading" description="暂无升级申请"></el-empty>
              <div
                v-for="req in requests"
                :key="req.id"
                class="request-card"
                :class="getRequestStatusClass(req.status)"
              >
                <div class="request-header">
                  <div class="requester-info">
                    <el-avatar :size="36" class="requester-avatar">
                      {{ req.user_name?.charAt(0) || '?' }}
                    </el-avatar>
                    <div class="requester-detail">
                      <span class="requester-name">{{ req.user_name }}</span>
                      <span class="request-time">{{ formatDate(req.created_at) }}</span>
                    </div>
                  </div>
                  <el-tag :type="getRequestTagType(req.status)" size="small">
                    {{ getRequestStatusLabel(req.status) }}
                  </el-tag>
                </div>
                <div class="request-body">
                  <div class="level-info">
                    <span class="level-badge current">Lv.{{ req.current_level }}</span>
                    <el-icon class="arrow-icon"><ArrowRight /></el-icon>
                    <span class="level-badge target">Lv.{{ req.requested_level }}</span>
                  </div>
                  <div class="exp-info">
                    <span>申请时经验: {{ req.experience_at_request }}</span>
                  </div>
                  <div v-if="req.status === 'rejected'" class="reject-info">
                    <p v-if="req.reject_reason"><strong>拒绝原因:</strong> {{ req.reject_reason }}</p>
                    <p v-if="req.exp_deducted > 0"><strong>扣除经验:</strong> {{ req.exp_deducted }}</p>
                    <p v-if="req.admin_name"><strong>处理人:</strong> {{ req.admin_name }}</p>
                  </div>
                  <div v-if="req.status === 'approved'" class="approve-info">
                    <p v-if="req.admin_name"><strong>处理人:</strong> {{ req.admin_name }}</p>
                  </div>
                </div>
                <div v-if="req.status === 'pending'" class="request-actions">
                  <el-button type="success" size="small" @click="handleApprove(req)">
                    <el-icon><Check /></el-icon>
                    通过
                  </el-button>
                  <el-button type="danger" size="small" @click="openRejectDialog(req)">
                    <el-icon><Close /></el-icon>
                    拒绝
                  </el-button>
                </div>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-main>

    <el-dialog
      v-model="rejectDialogVisible"
      title="拒绝升级申请"
      width="450px"
    >
      <el-form label-position="top">
        <el-form-item label="拒绝原因">
          <el-input
            v-model="rejectForm.reason"
            type="textarea"
            :rows="3"
            placeholder="请输入拒绝原因（可选）"
          />
        </el-form-item>
        <el-form-item label="扣除经验值">
          <el-input-number
            v-model="rejectForm.expDeducted"
            :min="0"
            :max="999"
            placeholder="输入要扣除的经验值"
            style="width: 100%"
          />
          <div class="form-tip">输入0表示不扣除经验值</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rejectDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="confirmReject" :loading="processing">确认拒绝</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const activeTab = ref('users')

const usersLoading = ref(false)
const users = ref([])
const selectedUser = ref(null)
const userMemos = ref([])
const memosLoading = ref(false)

const requestsLoading = ref(false)
const requests = ref([])
const requestFilter = ref('')

const rejectDialogVisible = ref(false)
const processing = ref(false)
const currentRejectRequest = ref(null)
const rejectForm = reactive({
  reason: '',
  expDeducted: 0
})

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

const getUrgencyType = (urgency) => {
  const types = {
    '紧急': 'danger',
    '高': 'warning',
    '普通': 'info',
    '低': 'success'
  }
  return types[urgency] || 'info'
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return dayjs(dateStr).format('YYYY-MM-DD HH:mm')
}

const loadUsers = async () => {
  usersLoading.value = true
  try {
    const result = await userStore.adminGetAllUsers()
    users.value = result.users
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '加载用户列表失败')
  } finally {
    usersLoading.value = false
  }
}

const selectUser = async (user) => {
  selectedUser.value = user
  userMemos.value = []
  memosLoading.value = true
  try {
    const result = await userStore.adminGetUserMemos(user.id)
    userMemos.value = result.memos
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '加载用户备忘失败')
  } finally {
    memosLoading.value = false
  }
}

const loadRequests = async () => {
  requestsLoading.value = true
  try {
    const result = await userStore.adminGetLevelUpRequests(requestFilter.value || null)
    requests.value = result.requests
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '加载升级申请失败')
  } finally {
    requestsLoading.value = false
  }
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

const getRequestStatusClass = (status) => {
  return `status-${status}`
}

const handleApprove = async (req) => {
  try {
    await ElMessageBox.confirm(
      `确定要通过用户 "${req.user_name}" 的升级申请吗？\n升级后等级将从 Lv.${req.current_level} 变为 Lv.${req.requested_level}，经验值将清零。`,
      '确认通过',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'info'
      }
    )

    processing.value = true
    await userStore.adminApproveLevelUp(req.id)
    ElMessage.success('升级申请已通过')
    loadRequests()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.message || '操作失败')
    }
  } finally {
    processing.value = false
  }
}

const openRejectDialog = (req) => {
  currentRejectRequest.value = req
  rejectForm.reason = ''
  rejectForm.expDeducted = 0
  rejectDialogVisible.value = true
}

const confirmReject = async () => {
  if (!currentRejectRequest.value) return

  try {
    processing.value = true
    await userStore.adminRejectLevelUp(
      currentRejectRequest.value.id,
      rejectForm.reason,
      rejectForm.expDeducted
    )
    ElMessage.success('升级申请已拒绝')
    rejectDialogVisible.value = false
    loadRequests()
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '操作失败')
  } finally {
    processing.value = false
  }
}

const goToMemo = () => {
  router.push('/memo')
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
  loadUsers()
  loadRequests()
})
</script>

<style scoped>
.admin-container {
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

.admin-tabs {
  background: #fff;
  border-radius: 8px;
  padding: 0 20px;
}

:deep(.el-tabs__header) {
  margin-bottom: 20px;
}

.content-container {
  display: flex;
  gap: 20px;
  min-height: 500px;
}

.user-list-panel {
  width: 320px;
  flex-shrink: 0;
  border-right: 1px solid #ebeef5;
  padding-right: 20px;
}

.user-memos-panel {
  flex: 1;
  padding-left: 20px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 1px solid #ebeef5;
}

.panel-header h3 {
  margin: 0;
  font-size: 16px;
  color: #303133;
}

.user-list {
  max-height: 550px;
  overflow-y: auto;
}

.user-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  margin-bottom: 8px;
}

.user-item:hover {
  background: #f5f7fa;
}

.user-item.is-selected {
  background: #ecf5ff;
  border: 1px solid #409eff;
}

.user-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  font-weight: 600;
}

.user-avatar.is-admin {
  background: linear-gradient(135deg, #f56c6c 0%, #e6a23c 100%);
}

.user-info-detail {
  flex: 1;
  min-width: 0;
}

.user-name-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.user-name {
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.user-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 2px;
}

.exp-text {
  font-size: 12px;
  color: #909399;
}

.user-id {
  font-size: 11px;
  color: #c0c4cc;
}

.memo-list {
  max-height: 550px;
  overflow-y: auto;
}

.memo-item {
  background: #fafafa;
  border-radius: 8px;
  padding: 12px 16px;
  margin-bottom: 12px;
  border-left: 3px solid #409eff;
}

.memo-item.is-assigned {
  border-left-color: #67c23a;
}

.memo-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.memo-title {
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.memo-desc {
  font-size: 13px;
  color: #606266;
  margin: 0 0 8px 0;
  line-height: 1.5;
}

.memo-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 12px;
  color: #909399;
}

.memo-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.requests-container {
  min-height: 500px;
}

.requests-header {
  display: flex;
  align-items: center;
  gap: 15px;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.requests-header h3 {
  margin: 0;
  font-size: 16px;
  color: #303133;
}

.requests-list {
  max-height: 550px;
  overflow-y: auto;
}

.request-card {
  background: #fafafa;
  border-radius: 12px;
  padding: 16px 20px;
  margin-bottom: 16px;
  border: 2px solid transparent;
  transition: all 0.2s ease;
}

.request-card:hover {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.request-card.status-pending {
  border-color: #e6a23c;
  background: #fdf6ec;
}

.request-card.status-approved {
  border-color: #67c23a;
  background: #f0f9eb;
}

.request-card.status-rejected {
  border-color: #f56c6c;
  background: #fef0f0;
}

.request-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.requester-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.requester-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  font-weight: 600;
}

.requester-detail {
  display: flex;
  flex-direction: column;
}

.requester-name {
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.request-time {
  font-size: 12px;
  color: #909399;
}

.request-body {
  padding: 12px 0;
  border-top: 1px solid rgba(0, 0, 0, 0.05);
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
}

.level-info {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.level-badge {
  padding: 6px 12px;
  border-radius: 6px;
  font-weight: 600;
  font-size: 14px;
}

.level-badge.current {
  background: #e4e7ed;
  color: #606266;
}

.level-badge.target {
  background: #667eea;
  color: #fff;
}

.arrow-icon {
  color: #909399;
}

.exp-info {
  font-size: 13px;
  color: #606266;
  margin-bottom: 8px;
}

.reject-info,
.approve-info {
  margin-top: 10px;
  padding: 10px;
  background: rgba(0, 0, 0, 0.03);
  border-radius: 6px;
  font-size: 13px;
  color: #606266;
}

.reject-info p,
.approve-info p {
  margin: 4px 0;
}

.request-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 12px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 6px;
}
</style>
