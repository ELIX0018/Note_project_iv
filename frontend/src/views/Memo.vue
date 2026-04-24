<template>
  <div class="memo-container">
    <el-header class="header">
      <div class="header-left">
        <h2 class="app-title">协作备忘录</h2>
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
        <el-badge :value="unreadCount" :hidden="unreadCount === 0" class="message-badge">
          <el-button type="primary" plain @click="openMessageDialog">
            <el-icon><ChatDotRound /></el-icon>
            留言
          </el-button>
        </el-badge>
        <el-button type="danger" plain @click="handleLogout">退出登录</el-button>
      </div>
    </el-header>

    <el-main class="main">
      <div class="action-bar">
        <el-button type="primary" @click="openCreateDialog">
          <el-icon><Plus /></el-icon>
          创建备忘录
        </el-button>
        <el-button type="success" @click="openAssignDialog">
          <el-icon><Share /></el-icon>
          分派给他人
        </el-button>
        <el-button type="warning" @click="goToGantt">
          <el-icon><Calendar /></el-icon>
          甘特图视图
        </el-button>
        <el-button type="success" @click="goToTaskSquare">
          <el-icon><Share /></el-icon>
          任务广场
        </el-button>
        <el-button type="default" @click="loadMemos">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>

      <div class="memo-stats" v-if="nearbyCount > 0">
        <el-alert
          :title="`您有 ${nearbyCount} 个事件即将在1小时内开始！`"
          type="warning"
          show-icon
          :closable="false"
        >
        </el-alert>
      </div>

      <div class="memo-grid" v-loading="loading">
        <el-empty
          v-if="memos.length === 0 && !loading"
          description="暂无备忘录，点击上方按钮创建"
        ></el-empty>

        <div
          v-for="memo in memos"
          :key="memo.id"
          class="memo-card"
          :class="{
            'is-time-nearby': isTimeNearby(memo),
            'is-assigned': memo.is_assigned
          }"
        >
          <div class="card-header">
            <div class="card-title">
              <el-tag :type="getUrgencyType(memo.urgency)" size="small">
                {{ memo.urgency }}
              </el-tag>
              <span class="title-text">{{ memo.title }}</span>
            </div>
            <div class="card-actions">
              <el-button type="primary" link size="small" @click="openEditDialog(memo)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button type="danger" link size="small" @click="handleDelete(memo)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>

          <div class="card-body">
            <p class="card-description" v-if="memo.description">
              {{ memo.description }}
            </p>
            <div class="card-info">
              <div class="info-item">
                <el-icon><Timer /></el-icon>
                <span :class="{ 'time-nearby': isTimeNearby(memo) }">
                  {{ formatDate(memo.start_time) }} - {{ formatDate(memo.end_time) }}
                </span>
              </div>
              <div class="info-item">
                <el-icon><Collection /></el-icon>
                <span>{{ memo.event_type }}</span>
              </div>
              <div class="info-item" v-if="memo.is_assigned">
                <el-icon><Share /></el-icon>
                <span>由 {{ memo.assigner_name || '他人' }} 分派</span>
              </div>
              <div class="info-item">
                <el-icon><Calendar /></el-icon>
                <span>创建于 {{ formatDate(memo.created_at) }}</span>
              </div>
            </div>
          </div>

          <div class="card-footer">
            <el-progress
              :percentage="getTimeProgress(memo)"
              :status="isTimeNearby(memo) ? 'exception' : 'success'"
              :stroke-width="4"
            ></el-progress>
          </div>
        </div>
      </div>
    </el-main>

    <el-dialog
      v-model="createDialogVisible"
      :title="editingMemo ? '编辑备忘录' : '创建备忘录'"
      width="500px"
      @close="resetForm"
    >
      <el-form
        ref="memoFormRef"
        :model="memoForm"
        :rules="memoRules"
        label-width="80px"
      >
        <el-form-item label="标题" prop="title">
          <el-input v-model="memoForm.title" placeholder="请输入备忘录标题" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input
            v-model="memoForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入描述（可选）"
          />
        </el-form-item>
        <el-form-item label="事件类型" prop="event_type">
          <el-select v-model="memoForm.event_type" placeholder="请选择事件类型" style="width: 100%">
            <el-option label="工作" value="工作" />
            <el-option label="生活" value="生活" />
            <el-option label="学习" value="学习" />
            <el-option label="会议" value="会议" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始时间" prop="start_time">
          <el-date-picker
            v-model="memoForm.start_time"
            type="datetime"
            placeholder="选择开始时间"
            style="width: 100%"
            :disabled-date="disabledDate"
          />
        </el-form-item>
        <el-form-item label="结束时间" prop="end_time">
          <el-date-picker
            v-model="memoForm.end_time"
            type="datetime"
            placeholder="选择结束时间"
            style="width: 100%"
            :disabled-date="disabledDate"
          />
        </el-form-item>
        <el-form-item label="紧急程度" prop="urgency">
          <el-radio-group v-model="memoForm.urgency">
            <el-radio-button label="紧急"></el-radio-button>
            <el-radio-button label="高"></el-radio-button>
            <el-radio-button label="普通"></el-radio-button>
            <el-radio-button label="低"></el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveMemo" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="assignDialogVisible"
      title="分派备忘录"
      width="500px"
      @close="resetAssignForm"
    >
      <el-form
        ref="assignFormRef"
        :model="assignForm"
        :rules="assignRules"
        label-width="80px"
      >
        <el-form-item label="目标用户" prop="target_user">
          <el-autocomplete
            v-model="assignForm.target_user"
            :fetch-suggestions="querySearchUser"
            placeholder="输入用户ID或用户名"
            style="width: 100%"
            @select="handleSelectUser"
          >
            <template #default="{ item }">
              <div class="user-suggestion">
                <span>{{ item.username }}</span>
                <el-tag type="info" size="small">ID: {{ item.id }}</el-tag>
              </div>
            </template>
          </el-autocomplete>
        </el-form-item>
        <el-form-item label="标题" prop="title">
          <el-input v-model="assignForm.title" placeholder="请输入备忘录标题" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input
            v-model="assignForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入描述（可选）"
          />
        </el-form-item>
        <el-form-item label="事件类型" prop="event_type">
          <el-select v-model="assignForm.event_type" placeholder="请选择事件类型" style="width: 100%">
            <el-option label="工作" value="工作" />
            <el-option label="生活" value="生活" />
            <el-option label="学习" value="学习" />
            <el-option label="会议" value="会议" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始时间" prop="start_time">
          <el-date-picker
            v-model="assignForm.start_time"
            type="datetime"
            placeholder="选择开始时间"
            style="width: 100%"
            :disabled-date="disabledDate"
          />
        </el-form-item>
        <el-form-item label="结束时间" prop="end_time">
          <el-date-picker
            v-model="assignForm.end_time"
            type="datetime"
            placeholder="选择结束时间"
            style="width: 100%"
            :disabled-date="disabledDate"
          />
        </el-form-item>
        <el-form-item label="紧急程度" prop="urgency">
          <el-radio-group v-model="assignForm.urgency">
            <el-radio-button label="紧急"></el-radio-button>
            <el-radio-button label="高"></el-radio-button>
            <el-radio-button label="普通"></el-radio-button>
            <el-radio-button label="低"></el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="assignDialogVisible = false">取消</el-button>
        <el-button type="success" @click="handleAssign" :loading="assigning">分派</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="messageDialogVisible"
      title="消息中心"
      width="700px"
      @close="resetMessageForm"
    >
      <el-tabs v-model="messageTab" @tab-change="handleTabChange">
        <el-tab-pane label="收到的消息" name="received">
          <div class="message-list">
            <el-empty v-if="receivedMessages.length === 0" description="暂无消息"></el-empty>
            <div
              v-for="msg in receivedMessages"
              :key="msg.id"
              class="message-card"
              :class="{ 'is-unread': !msg.is_read }"
              @click="handleMessageClick(msg)"
            >
              <div class="message-header">
                <div class="message-sender">
                  <el-avatar :size="32" class="message-avatar">
                    {{ msg.sender_name?.charAt(0) || '?' }}
                  </el-avatar>
                  <div class="sender-info">
                    <span class="sender-name">{{ msg.sender_name }}</span>
                    <span class="message-time">{{ formatDate(msg.created_at) }}</span>
                  </div>
                </div>
                <div class="message-type-tag">
                  <el-tag v-if="msg.message_type === 'task_request'" :type="getMessageType(msg).type" size="small">
                    {{ getMessageType(msg).label }}
                  </el-tag>
                  <el-tag v-else-if="msg.message_type === 'notification'" type="info" size="small">
                    通知
                  </el-tag>
                  <el-tag v-else type="primary" size="small">
                    留言
                  </el-tag>
                  <template v-if="msg.message_type === 'task_request'">
                    <el-tag v-if="msg.task_status === 'accepted'" type="success" size="small" effect="plain">
                      已接受
                    </el-tag>
                    <el-tag v-else-if="msg.task_status === 'rejected'" type="danger" size="small" effect="plain">
                      已拒绝
                    </el-tag>
                  </template>
                </div>
              </div>
              <div class="message-content">
                <template v-if="msg.message_type === 'task_request'">
                  <div class="task-preview">
                    <div class="task-title-row">
                      <el-tag :type="getUrgencyType(msg.task_urgency)" size="small">{{ msg.task_urgency }}</el-tag>
                      <span class="task-title-text">{{ msg.task_title }}</span>
                    </div>
                    <p v-if="msg.task_description" class="task-desc">{{ msg.task_description }}</p>
                    <div class="task-meta">
                      <span><el-icon><Timer /></el-icon> {{ formatDate(msg.task_start_time) }} - {{ formatDate(msg.task_end_time) }}</span>
                      <span><el-icon><Collection /></el-icon> {{ msg.task_event_type }}</span>
                    </div>
                  </div>
                  <div class="task-actions" v-if="msg.task_status === 'pending'">
                    <el-button type="primary" size="small" @click.stop="handleAcceptTask(msg)">
                      <el-icon><Check /></el-icon>
                      接受任务
                    </el-button>
                    <el-button type="danger" size="small" @click.stop="handleRejectTask(msg)">
                      <el-icon><Close /></el-icon>
                      拒绝任务
                    </el-button>
                  </div>
                </template>
                <template v-else>
                  <p class="text-message">{{ msg.content }}</p>
                </template>
              </div>
            </div>
          </div>
        </el-tab-pane>
        <el-tab-pane label="发送的消息" name="sent">
          <div class="message-list">
            <el-empty v-if="sentMessages.length === 0" description="暂无发送的消息"></el-empty>
            <div
              v-for="msg in sentMessages"
              :key="msg.id"
              class="message-card"
            >
              <div class="message-header">
                <div class="message-sender">
                  <el-avatar :size="32" class="message-avatar">
                    {{ msg.receiver_name?.charAt(0) || '?' }}
                  </el-avatar>
                  <div class="sender-info">
                    <span class="sender-name">发给: {{ msg.receiver_name }}</span>
                    <span class="message-time">{{ formatDate(msg.created_at) }}</span>
                  </div>
                </div>
                <div class="message-type-tag">
                  <el-tag v-if="msg.message_type === 'task_request'" :type="getMessageType(msg).type" size="small">
                    {{ getMessageType(msg).label }}
                  </el-tag>
                  <el-tag v-else-if="msg.message_type === 'notification'" type="info" size="small">
                    通知
                  </el-tag>
                  <el-tag v-else type="primary" size="small">
                    留言
                  </el-tag>
                  <template v-if="msg.message_type === 'task_request'">
                    <el-tag v-if="msg.task_status === 'accepted'" type="success" size="small" effect="plain">
                      已接受
                    </el-tag>
                    <el-tag v-else-if="msg.task_status === 'rejected'" type="danger" size="small" effect="plain">
                      已拒绝
                    </el-tag>
                    <el-tag v-else-if="msg.task_status === 'pending'" type="warning" size="small" effect="plain">
                      等待确认
                    </el-tag>
                  </template>
                </div>
              </div>
              <div class="message-content">
                <template v-if="msg.message_type === 'task_request'">
                  <div class="task-preview">
                    <div class="task-title-row">
                      <el-tag :type="getUrgencyType(msg.task_urgency)" size="small">{{ msg.task_urgency }}</el-tag>
                      <span class="task-title-text">{{ msg.task_title }}</span>
                    </div>
                    <p v-if="msg.task_description" class="task-desc">{{ msg.task_description }}</p>
                    <div class="task-meta">
                      <span><el-icon><Timer /></el-icon> {{ formatDate(msg.task_start_time) }} - {{ formatDate(msg.task_end_time) }}</span>
                      <span><el-icon><Collection /></el-icon> {{ msg.task_event_type }}</span>
                    </div>
                  </div>
                </template>
                <template v-else>
                  <p class="text-message">{{ msg.content }}</p>
                </template>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button type="primary" @click="openSendMessageDialog">
          <el-icon><Plus /></el-icon>
          发送新留言
        </el-button>
        <el-button @click="messageDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="sendMessageDialogVisible"
      title="发送留言"
      width="500px"
      @close="resetSendMessageForm"
    >
      <el-form
        ref="sendMessageFormRef"
        :model="sendMessageForm"
        :rules="sendMessageRules"
        label-width="80px"
      >
        <el-form-item label="目标用户" prop="target_user">
          <el-autocomplete
            v-model="sendMessageForm.target_user"
            :fetch-suggestions="querySearchUser"
            placeholder="输入用户ID或用户名"
            style="width: 100%"
            @select="handleSelectMessageUser"
          >
            <template #default="{ item }">
              <div class="user-suggestion">
                <span>{{ item.username }}</span>
                <el-tag type="info" size="small">ID: {{ item.id }}</el-tag>
              </div>
            </template>
          </el-autocomplete>
        </el-form-item>
        <el-form-item label="留言内容" prop="content">
          <el-input
            v-model="sendMessageForm.content"
            type="textarea"
            :rows="4"
            placeholder="请输入留言内容"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="sendMessageDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSendMessage" :loading="sendingMessage">发送</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="rejectDialogVisible"
      title="拒绝任务"
      width="400px"
    >
      <el-form label-width="0">
        <el-form-item>
          <el-input
            v-model="rejectReason"
            type="textarea"
            :rows="3"
            placeholder="请输入拒绝原因（可选）"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rejectDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="confirmRejectTask">确认拒绝</el-button>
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
const saving = ref(false)
const assigning = ref(false)
const memos = ref([])
const createDialogVisible = ref(false)
const assignDialogVisible = ref(false)
const editingMemo = ref(null)
const memoFormRef = ref(null)
const assignFormRef = ref(null)

const levelProgressVisible = ref(false)
const requestingLevelUp = ref(false)
const loadingHistory = ref(false)
const levelUpRequests = ref([])

const hasPendingRequest = computed(() => {
  return levelUpRequests.value.some(req => req.status === 'pending')
})

const memoForm = reactive({
  title: '',
  description: '',
  event_type: '工作',
  start_time: null,
  end_time: null,
  urgency: '普通'
})

const assignForm = reactive({
  target_user: '',
  title: '',
  description: '',
  event_type: '工作',
  start_time: null,
  end_time: null,
  urgency: '普通'
})

const memoRules = {
  title: [
    { required: true, message: '请输入标题', trigger: 'blur' }
  ],
  event_type: [
    { required: true, message: '请选择事件类型', trigger: 'change' }
  ],
  start_time: [
    { required: true, message: '请选择开始时间', trigger: 'change' }
  ],
  end_time: [
    { required: true, message: '请选择结束时间', trigger: 'change' }
  ]
}

const assignRules = {
  target_user: [
    { required: true, message: '请选择目标用户', trigger: 'blur' }
  ],
  title: [
    { required: true, message: '请输入标题', trigger: 'blur' }
  ],
  start_time: [
    { required: true, message: '请选择开始时间', trigger: 'change' }
  ],
  end_time: [
    { required: true, message: '请选择结束时间', trigger: 'change' }
  ]
}

const nearbyCount = computed(() => {
  return memos.value.filter(memo => isTimeNearby(memo)).length
})

const isTimeNearby = (memo) => {
  const now = dayjs()
  const startTime = dayjs(memo.start_time)
  const diffMinutes = startTime.diff(now, 'minute')
  return diffMinutes > 0 && diffMinutes <= 60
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
  return dayjs(dateStr).format('YYYY-MM-DD HH:mm')
}

const getTimeProgress = (memo) => {
  const now = dayjs()
  const startTime = dayjs(memo.start_time)
  const endTime = dayjs(memo.end_time)
  
  if (now.isBefore(startTime)) {
    const total = endTime.diff(startTime, 'minute')
    const remaining = startTime.diff(now, 'minute')
    const progress = Math.max(0, Math.min(100, (1 - remaining / Math.max(total, 60)) * 100))
    return Math.round(progress)
  } else if (now.isAfter(startTime) && now.isBefore(endTime)) {
    const total = endTime.diff(startTime, 'minute')
    const elapsed = now.diff(startTime, 'minute')
    const progress = Math.max(0, Math.min(100, (elapsed / Math.max(total, 60)) * 100))
    return Math.round(progress)
  } else {
    return 100
  }
}

const disabledDate = (time) => {
  return time.getTime() < Date.now() - 8.64e7
}

const loadMemos = async () => {
  loading.value = true
  try {
    memos.value = await userStore.getMemos()
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '加载备忘录失败')
  } finally {
    loading.value = false
  }
}

const openCreateDialog = () => {
  editingMemo.value = null
  resetForm()
  createDialogVisible.value = true
}

const openEditDialog = (memo) => {
  editingMemo.value = memo
  memoForm.title = memo.title
  memoForm.description = memo.description || ''
  memoForm.event_type = memo.event_type
  memoForm.start_time = dayjs(memo.start_time).toDate()
  memoForm.end_time = dayjs(memo.end_time).toDate()
  memoForm.urgency = memo.urgency
  createDialogVisible.value = true
}

const openAssignDialog = () => {
  resetAssignForm()
  assignDialogVisible.value = true
}

const resetForm = () => {
  editingMemo.value = null
  memoForm.title = ''
  memoForm.description = ''
  memoForm.event_type = '工作'
  memoForm.start_time = null
  memoForm.end_time = null
  memoForm.urgency = '普通'
  memoFormRef.value?.resetFields()
}

const resetAssignForm = () => {
  assignForm.target_user = ''
  assignForm.title = ''
  assignForm.description = ''
  assignForm.event_type = '工作'
  assignForm.start_time = null
  assignForm.end_time = null
  assignForm.urgency = '普通'
  assignFormRef.value?.resetFields()
}

const handleSaveMemo = async () => {
  const valid = await memoFormRef.value.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    const memoData = {
      title: memoForm.title,
      description: memoForm.description,
      event_type: memoForm.event_type,
      start_time: dayjs(memoForm.start_time).toISOString(),
      end_time: dayjs(memoForm.end_time).toISOString(),
      urgency: memoForm.urgency
    }

    if (editingMemo.value) {
      await userStore.updateMemo(editingMemo.value.id, memoData)
      ElMessage.success('更新成功')
    } else {
      await userStore.createMemo(memoData)
      ElMessage.success('创建成功')
    }

    createDialogVisible.value = false
    loadMemos()
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

const handleDelete = async (memo) => {
  try {
    await ElMessageBox.confirm('确定要删除这个备忘录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await userStore.deleteMemo(memo.id)
    ElMessage.success('删除成功')
    loadMemos()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.message || '删除失败')
    }
  }
}

const querySearchUser = async (queryString, cb) => {
  if (!queryString) {
    cb([])
    return
  }

  try {
    const users = await userStore.searchUsers(queryString)
    const suggestions = users.map(user => ({
      ...user,
      value: user.username
    }))
    cb(suggestions)
  } catch (error) {
    cb([])
  }
}

const handleSelectUser = (item) => {
  assignForm.target_user = item.id
}

const handleAssign = async () => {
  const valid = await assignFormRef.value.validate().catch(() => false)
  if (!valid) return

  assigning.value = true
  try {
    const assignData = {
      target_user: assignForm.target_user,
      title: assignForm.title,
      description: assignForm.description,
      event_type: assignForm.event_type,
      start_time: dayjs(assignForm.start_time).toISOString(),
      end_time: dayjs(assignForm.end_time).toISOString(),
      urgency: assignForm.urgency
    }

    await userStore.assignMemo(assignData)
    ElMessage.success('任务请求已发送，等待对方确认')
    assignDialogVisible.value = false
    loadMessages()
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '分派失败')
  } finally {
    assigning.value = false
  }
}

const goToGantt = () => {
  router.push('/gantt')
}

const goToTaskSquare = () => {
  router.push('/task-square')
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

const getLevelTitle = (level) => {
  const titles = {
    1: '新手',
    2: '初级',
    3: '中级',
    4: '高级',
    5: '专家',
    6: '大师'
  }
  return titles[level] || '新手'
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

const refreshCurrentUser = async () => {
  try {
    const userData = await userStore.getCurrentUser()
    userStore.updateUserInStore(userData)
  } catch (error) {
    console.error('刷新用户信息失败:', error)
  }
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

const unreadCount = ref(0)
const messageDialogVisible = ref(false)
const sendMessageDialogVisible = ref(false)
const rejectDialogVisible = ref(false)
const messageTab = ref('received')
const messages = ref([])
const sendingMessage = ref(false)
const selectedTaskMessage = ref(null)
const rejectReason = ref('')
const sendMessageFormRef = ref(null)

const sendMessageForm = reactive({
  target_user: '',
  content: ''
})

const sendMessageRules = {
  target_user: [
    { required: true, message: '请选择目标用户', trigger: 'blur' }
  ],
  content: [
    { required: true, message: '请输入留言内容', trigger: 'blur' }
  ]
}

const receivedMessages = computed(() => {
  return messages.value.filter(msg => msg.receiver_id === userStore.user?.id)
})

const sentMessages = computed(() => {
  return messages.value.filter(msg => 
    msg.sender_id === userStore.user?.id && 
    msg.message_type !== 'notification'
  )
})

const loadMessages = async () => {
  try {
    const result = await userStore.getMessages()
    messages.value = result.messages
    unreadCount.value = result.unread_count
  } catch (error) {
    console.error('加载消息失败:', error)
  }
}

const loadUnreadCount = async () => {
  try {
    const result = await userStore.getUnreadCount()
    unreadCount.value = result.unread_count
  } catch (error) {
    console.error('加载未读消息数失败:', error)
  }
}

const openMessageDialog = async () => {
  messageDialogVisible.value = true
  await loadMessages()
}

const handleTabChange = () => {
}

const handleMessageClick = async (msg) => {
  if (!msg.is_read && msg.receiver_id === userStore.user?.id) {
    try {
      await userStore.markMessageRead(msg.id)
      msg.is_read = true
      unreadCount.value = Math.max(0, unreadCount.value - 1)
    } catch (error) {
      console.error('标记已读失败:', error)
    }
  }
}

const getMessageType = (msg) => {
  if (msg.message_type === 'task_request') {
    if (msg.task_status === 'pending') {
      return { type: 'warning', label: '任务请求' }
    } else if (msg.task_status === 'accepted') {
      return { type: 'success', label: '已接受' }
    } else if (msg.task_status === 'rejected') {
      return { type: 'danger', label: '已拒绝' }
    }
  } else if (msg.message_type === 'notification') {
    return { type: 'info', label: '通知' }
  }
  return { type: 'primary', label: '留言' }
}

const handleAcceptTask = async (msg) => {
  try {
    await ElMessageBox.confirm('确定要接受这个任务吗？接受后会添加到您的备忘录中。', '确认接受', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    })

    await userStore.acceptTaskRequest(msg.id)
    ElMessage.success('任务已接受并添加到备忘录')
    msg.task_status = 'accepted'
    loadMemos()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.message || '接受任务失败')
    }
  }
}

const handleRejectTask = (msg) => {
  selectedTaskMessage.value = msg
  rejectReason.value = ''
  rejectDialogVisible.value = true
}

const confirmRejectTask = async () => {
  if (!selectedTaskMessage.value) return

  try {
    await userStore.rejectTaskRequest(selectedTaskMessage.value.id, rejectReason.value)
    ElMessage.success('任务已拒绝，已通知指派方')
    selectedTaskMessage.value.task_status = 'rejected'
    rejectDialogVisible.value = false
    selectedTaskMessage.value = null
    rejectReason.value = ''
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '拒绝任务失败')
  }
}

const openSendMessageDialog = () => {
  resetSendMessageForm()
  sendMessageDialogVisible.value = true
}

const resetSendMessageForm = () => {
  sendMessageForm.target_user = ''
  sendMessageForm.content = ''
  sendMessageFormRef.value?.resetFields()
}

const resetMessageForm = () => {
  messageTab.value = 'received'
}

const handleSelectMessageUser = (item) => {
  sendMessageForm.target_user = item.id
}

const handleSendMessage = async () => {
  const valid = await sendMessageFormRef.value.validate().catch(() => false)
  if (!valid) return

  sendingMessage.value = true
  try {
    const messageData = {
      target_user: sendMessageForm.target_user,
      message_type: 'text',
      content: sendMessageForm.content
    }

    await userStore.sendMessage(messageData)
    ElMessage.success('留言发送成功')
    sendMessageDialogVisible.value = false
    messageDialogVisible.value = false
    loadMessages()
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '发送失败')
  } finally {
    sendingMessage.value = false
  }
}

onMounted(() => {
  loadMemos()
  loadUnreadCount()
  refreshCurrentUser()
  
  const interval = setInterval(() => {
    loadUnreadCount()
  }, 30000)
})
</script>

<style scoped>
.memo-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 30px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

.app-title {
  color: #fff;
  font-size: 24px;
  margin: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #fff;
}

.user-icon {
  font-size: 20px;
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

.memo-stats {
  margin-bottom: 20px;
}

.memo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 20px;
}

.memo-card {
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  transition: all 0.3s ease;
  border: 2px solid transparent;
}

.memo-card:hover {
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.memo-card.is-time-nearby {
  border-color: #f56c6c;
  animation: pulse 2s infinite;
}

.time-nearby {
  color: #f56c6c;
  font-weight: 600;
}

.memo-card.is-assigned {
  border-left: 4px solid #67c23a;
}

@keyframes pulse {
  0%, 100% {
    box-shadow: 0 2px 12px rgba(245, 108, 108, 0.2);
  }
  50% {
    box-shadow: 0 2px 20px rgba(245, 108, 108, 0.4);
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #f0f0f0;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}

.title-text {
  font-weight: 600;
  font-size: 16px;
  color: #333;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-actions {
  display: flex;
  gap: 4px;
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
}

.user-suggestion {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.message-badge {
  display: flex;
  align-items: center;
}

.message-list {
  max-height: 500px;
  overflow-y: auto;
  padding: 5px;
}

.message-card {
  background: #fff;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
  border: 1px solid #ebeef5;
  transition: all 0.3s ease;
  cursor: pointer;
}

.message-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.1);
}

.message-card.is-unread {
  background: #fafafa;
  border-left: 3px solid #409eff;
}

.message-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.message-sender {
  display: flex;
  align-items: center;
  gap: 10px;
}

.message-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  font-weight: 600;
}

.sender-info {
  display: flex;
  flex-direction: column;
}

.sender-name {
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.message-time {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.message-type-tag {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.message-content {
  padding-left: 42px;
}

.text-message {
  color: #606266;
  font-size: 14px;
  line-height: 1.6;
  margin: 0;
}

.task-preview {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 12px;
  margin-bottom: 10px;
}

.task-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.task-title-text {
  font-weight: 600;
  color: #303133;
  font-size: 15px;
}

.task-desc {
  color: #606266;
  font-size: 13px;
  line-height: 1.5;
  margin: 0 0 8px 0;
}

.task-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #909399;
}

.task-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.task-actions {
  display: flex;
  gap: 10px;
  padding-left: 42px;
}

:deep(.el-tabs__content) {
  min-height: 400px;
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
  font-size: 14px;
}

.exp-text {
  font-size: 11px;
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
