<template>
  <div class="gantt-container">
    <el-header class="header">
      <div class="header-left">
        <h2 class="app-title">甘特图视图</h2>
        <el-button type="primary" link @click="goToMemo">
          <el-icon><ArrowLeft /></el-icon>
          返回备忘录
        </el-button>
      </div>
      <div class="header-right">
        <el-button type="success" plain @click="goToTaskSquare">
          <el-icon><Share /></el-icon>
          任务广场
        </el-button>
        <div class="user-info">
          <el-icon class="user-icon"><User /></el-icon>
          <span class="username">{{ userStore.user?.username }}</span>
          <el-tag type="info" size="small">ID: {{ userStore.user?.id }}</el-tag>
          <el-tag :type="getLevelTagType(userStore.user?.level)" size="small">
            等级: {{ userStore.user?.level || 1 }}
          </el-tag>
        </div>
        <el-button type="danger" plain @click="handleLogout">退出登录</el-button>
      </div>
    </el-header>

    <el-main class="main">
      <div class="control-bar">
        <div class="view-controls">
          <el-button-group>
            <el-button :type="viewMode === 'week' ? 'primary' : 'default'" @click="viewMode = 'week'">周视图</el-button>
            <el-button :type="viewMode === 'month' ? 'primary' : 'default'" @click="viewMode = 'month'">月视图</el-button>
          </el-button-group>
          <el-button-group>
            <el-button @click="navigateDate(-1)">
              <el-icon><ArrowLeft /></el-icon>
            </el-button>
            <el-button @click="resetToday">今天</el-button>
            <el-button @click="navigateDate(1)">
              <el-icon><ArrowRight /></el-icon>
            </el-button>
          </el-button-group>
          <span class="current-range">{{ currentRangeText }}</span>
        </div>

        <div class="user-switch">
          <el-input
            v-model="searchUserId"
            placeholder="输入用户ID查看其时间安排"
            style="width: 220px"
            clearable
            @clear="resetToCurrentUser"
          >
            <template #suffix>
              <el-button type="primary" link @click="searchUser">
                <el-icon><Search /></el-icon>
              </el-button>
            </template>
          </el-input>
          <div v-if="viewingUser && viewingUser.id !== userStore.user?.id" class="viewing-info">
            <el-tag type="warning">
              正在查看: {{ viewingUser.username }} (ID: {{ viewingUser.id }})
              <el-button type="primary" link @click="resetToCurrentUser">返回我的视图</el-button>
            </el-tag>
          </div>
        </div>
      </div>

      <div class="legend-bar">
        <div class="legend-item">
          <div class="legend-color my-event"></div>
          <span>我的事件</span>
        </div>
        <div class="legend-item">
          <div class="legend-color assigned-event"></div>
          <span>他人指派</span>
        </div>
        <div class="legend-item">
          <div class="legend-color urgent-event"></div>
          <span>紧急事件</span>
        </div>
      </div>

      <div class="gantt-wrapper" v-loading="loading">
        <div v-if="memos.length === 0 && !loading" class="empty-state">
          <el-empty description="当前时间范围内暂无事件"></el-empty>
        </div>

        <div v-else class="gantt-grid">
          <div class="time-header">
            <div class="time-row-label">时间</div>
            <div class="time-columns">
              <div
                v-for="day in visibleDays"
                :key="day.dateStr"
                class="time-column"
                :class="{ 'is-today': day.isToday, 'is-weekend': day.isWeekend }"
              >
                <div class="day-label">{{ day.dayOfWeek }}</div>
                <div class="date-label">{{ day.date }}</div>
              </div>
            </div>
          </div>

          <div class="gantt-body">
            <div class="time-labels">
              <div
                v-for="hour in hours"
                :key="hour"
                class="time-label"
                :class="{ 'is-current': isCurrentHour(hour) }"
              >
                {{ hour.toString().padStart(2, '0') }}:00
              </div>
            </div>

            <div class="gantt-area">
              <div class="grid-lines">
                <div
                  v-for="day in visibleDays"
                  :key="day.dateStr"
                  class="grid-column"
                  :class="{ 'is-weekend': day.isWeekend }"
                >
                  <div
                    v-for="hour in hours"
                    :key="hour"
                    class="grid-cell"
                    :class="{ 'is-current-hour': isCurrentHour(hour) && day.isToday }"
                    @click="handleTimeSlotClick(day.dateStr, hour)"
                  ></div>
                </div>
              </div>

              <div class="events-layer">
                <div
                  v-for="(dayEvents, dayIndex) in eventsByDay"
                  :key="dayIndex"
                  class="day-events"
                  :style="{ left: dayIndex * 100 / visibleDays.length + '%', width: 100 / visibleDays.length + '%' }"
                >
                  <div
                    v-for="event in dayEvents"
                    :key="event.id"
                    class="event-bar"
                    :class="getEventClass(event)"
                    :style="getEventStyle(event)"
                    @click.stop="handleEventClick(event)"
                  >
                    <div class="event-title">{{ event.title }}</div>
                    <div class="event-time">{{ formatEventTime(event) }}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </el-main>

    <el-dialog
      v-model="timeSlotDialogVisible"
      :title="`${selectedDate} ${selectedHour.toString().padStart(2, '0')}:00 - ${(selectedHour + 1).toString().padStart(2, '0')}:00 的事件`"
      width="600px"
    >
      <div v-if="timeSlotEvents.length === 0">
        <el-empty description="该时间段暂无事件"></el-empty>
      </div>
      <div v-else>
        <div
          v-for="event in timeSlotEvents"
          :key="event.id"
          class="event-card"
          :class="getEventCardClass(event)"
          @click="handleEventClick(event)"
        >
          <div class="event-card-header">
            <el-tag :type="getUrgencyType(event.urgency)" size="small">
              {{ event.urgency }}
            </el-tag>
            <span class="event-card-title">{{ event.title }}</span>
            <el-tag v-if="event.is_assigned" type="success" size="small">指派</el-tag>
          </div>
          <div class="event-card-body">
            <p v-if="event.description" class="event-card-desc">{{ event.description }}</p>
            <div class="event-card-info">
              <span><el-icon><Timer /></el-icon> {{ formatDate(event.start_time) }} - {{ formatDate(event.end_time) }}</span>
              <span><el-icon><Collection /></el-icon> {{ event.event_type }}</span>
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="timeSlotDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="eventDetailDialogVisible"
      title="事件详情"
      width="500px"
    >
      <el-descriptions :column="1" border v-if="selectedEvent">
        <el-descriptions-item label="标题">{{ selectedEvent.title }}</el-descriptions-item>
        <el-descriptions-item label="描述">{{ selectedEvent.description || '无' }}</el-descriptions-item>
        <el-descriptions-item label="事件类型">
          <el-tag>{{ selectedEvent.event_type }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="紧急程度">
          <el-tag :type="getUrgencyType(selectedEvent.urgency)">{{ selectedEvent.urgency }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="开始时间">{{ formatDate(selectedEvent.start_time) }}</el-descriptions-item>
        <el-descriptions-item label="结束时间">{{ formatDate(selectedEvent.end_time) }}</el-descriptions-item>
        <el-descriptions-item label="来源">
          <el-tag v-if="selectedEvent.is_assigned" type="success">
            由 {{ selectedEvent.assigner_name || '他人' }} 指派
          </el-tag>
          <el-tag v-else type="primary">我创建的</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(selectedEvent.created_at) }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="eventDetailDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const memos = ref([])
const viewMode = ref('week')
const currentDate = ref(dayjs())
const searchUserId = ref('')
const viewingUser = ref(null)

const timeSlotDialogVisible = ref(false)
const eventDetailDialogVisible = ref(false)
const selectedDate = ref('')
const selectedHour = ref(0)
const selectedEvent = ref(null)
const timeSlotEvents = ref([])

const hours = Array.from({ length: 24 }, (_, i) => i)

const visibleDays = computed(() => {
  const days = []
  let startDate = currentDate.value.startOf(viewMode.value === 'week' ? 'week' : 'month')
  const endDate = currentDate.value.endOf(viewMode.value === 'week' ? 'week' : 'month')
  
  let day = startDate
  while (day.isBefore(endDate) || day.isSame(endDate, 'day')) {
    days.push({
      dateStr: day.format('YYYY-MM-DD'),
      date: day.format('MM/DD'),
      dayOfWeek: ['日', '一', '二', '三', '四', '五', '六'][day.day()],
      isToday: day.isSame(dayjs(), 'day'),
      isWeekend: day.day() === 0 || day.day() === 6
    })
    day = day.add(1, 'day')
  }
  return days
})

const currentRangeText = computed(() => {
  if (viewMode.value === 'week') {
    const start = currentDate.value.startOf('week').format('YYYY-MM-DD')
    const end = currentDate.value.endOf('week').format('YYYY-MM-DD')
    return `${start} 至 ${end}`
  } else {
    return currentDate.value.format('YYYY年MM月')
  }
})

const eventsByDay = computed(() => {
  const dayEvents = visibleDays.value.map(() => [])
  
  memos.value.forEach(memo => {
    const startTime = dayjs(memo.start_time)
    const endTime = dayjs(memo.end_time)
    
    visibleDays.value.forEach((day, dayIndex) => {
      const dayStart = dayjs(day.dateStr)
      const dayEnd = dayStart.add(1, 'day')
      
      if (endTime.isAfter(dayStart) && startTime.isBefore(dayEnd)) {
        dayEvents[dayIndex].push({
          ...memo,
          dayDateStr: day.dateStr
        })
      }
    })
  })
  
  return dayEvents
})

const navigateDate = (direction) => {
  if (viewMode.value === 'week') {
    currentDate.value = currentDate.value.add(direction, 'week')
  } else {
    currentDate.value = currentDate.value.add(direction, 'month')
  }
}

const resetToday = () => {
  currentDate.value = dayjs()
}

const loadMemos = async () => {
  loading.value = true
  try {
    if (viewingUser.value && viewingUser.value.id !== userStore.user?.id) {
      const result = await userStore.getUserMemos(viewingUser.value.id)
      memos.value = result.memos
    } else {
      memos.value = await userStore.getMemos()
    }
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '加载备忘失败')
  } finally {
    loading.value = false
  }
}

const searchUser = async () => {
  if (!searchUserId.value.trim()) {
    ElMessage.warning('请输入用户ID')
    return
  }
  
  try {
    const result = await userStore.getUserMemos(searchUserId.value.trim())
    viewingUser.value = result.user
    memos.value = result.memos
    ElMessage.success(`已切换到用户: ${result.user.username}`)
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '用户不存在或加载失败')
  }
}

const resetToCurrentUser = () => {
  viewingUser.value = null
  searchUserId.value = ''
  loadMemos()
}

const isCurrentHour = (hour) => {
  return dayjs().hour() === hour
}

const getEventClass = (event) => {
  const classes = []
  if (event.is_assigned) {
    classes.push('is-assigned')
  }
  if (event.urgency === '紧急') {
    classes.push('is-urgent')
  } else if (event.urgency === '高') {
    classes.push('is-high')
  }
  return classes
}

const getEventCardClass = (event) => {
  const classes = ['event-card-item']
  if (event.is_assigned) {
    classes.push('is-assigned')
  }
  if (event.urgency === '紧急') {
    classes.push('is-urgent')
  }
  return classes
}

const getEventStyle = (event) => {
  const dayStart = dayjs(event.dayDateStr)
  const eventStart = dayjs(event.start_time)
  const eventEnd = dayjs(event.end_time)
  
  const dayEnd = dayStart.add(1, 'day')
  
  const actualStart = eventStart.isBefore(dayStart) ? dayStart : eventStart
  const actualEnd = eventEnd.isAfter(dayEnd) ? dayEnd : eventEnd
  
  const startMinutes = actualStart.hour() * 60 + actualStart.minute()
  const durationMinutes = actualEnd.diff(actualStart, 'minute')
  
  const top = (startMinutes / (24 * 60)) * 100
  const height = (durationMinutes / (24 * 60)) * 100
  
  return {
    top: `${top}%`,
    height: `${Math.max(height, 3)}%`
  }
}

const handleTimeSlotClick = (dateStr, hour) => {
  selectedDate.value = dateStr
  selectedHour.value = hour
  
  const slotStart = dayjs(`${dateStr} ${hour.toString().padStart(2, '0')}:00:00`)
  const slotEnd = slotStart.add(1, 'hour')
  
  timeSlotEvents.value = memos.value.filter(memo => {
    const memoStart = dayjs(memo.start_time)
    const memoEnd = dayjs(memo.end_time)
    return memoEnd.isAfter(slotStart) && memoStart.isBefore(slotEnd)
  })
  
  timeSlotDialogVisible.value = true
}

const handleEventClick = (event) => {
  selectedEvent.value = event
  timeSlotDialogVisible.value = false
  eventDetailDialogVisible.value = true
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

const formatEventTime = (event) => {
  const start = dayjs(event.start_time)
  const end = dayjs(event.end_time)
  const dayStart = dayjs(event.dayDateStr)
  const dayEnd = dayStart.add(1, 'day')
  
  const actualStart = start.isBefore(dayStart) ? dayStart : start
  const actualEnd = end.isAfter(dayEnd) ? dayEnd : end
  
  return `${actualStart.format('HH:mm')} - ${actualEnd.format('HH:mm')}`
}

const goToMemo = () => {
  router.push('/memo')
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

watch([viewMode, currentDate], () => {
  loadMemos()
}, { deep: true })

onMounted(() => {
  viewingUser.value = null
  loadMemos()
})
</script>

<style scoped>
.gantt-container {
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
  padding: 12px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.control-bar {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}

.view-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.current-range {
  font-size: 13px;
  color: #606266;
  font-weight: 500;
}

.user-switch {
  display: flex;
  flex-direction: column;
  gap: 6px;
  align-items: flex-end;
}

.viewing-info {
  font-size: 12px;
}

.legend-bar {
  display: flex;
  gap: 15px;
  margin-bottom: 10px;
  padding: 8px 12px;
  background: #fff;
  border-radius: 6px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: #606266;
}

.legend-color {
  width: 12px;
  height: 12px;
  border-radius: 2px;
}

.legend-color.my-event {
  background: #409eff;
}

.legend-color.assigned-event {
  background: #67c23a;
}

.legend-color.urgent-event {
  background: #f56c6c;
}

.gantt-wrapper {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.empty-state {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.gantt-grid {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.time-header {
  display: flex;
  border-bottom: 1px solid #e4e7ed;
  background: #fafafa;
  flex-shrink: 0;
}

.time-row-label {
  width: 50px;
  min-width: 50px;
  padding: 6px;
  text-align: center;
  font-weight: 600;
  color: #606266;
  border-right: 1px solid #e4e7ed;
  font-size: 11px;
}

.time-columns {
  flex: 1;
  display: flex;
  overflow-x: auto;
}

.time-column {
  flex: 1;
  min-width: 70px;
  max-width: 120px;
  padding: 4px 2px;
  text-align: center;
  border-right: 1px solid #e4e7ed;
  font-size: 11px;
}

.time-column.is-today {
  background: #ecf5ff;
  font-weight: 600;
}

.time-column.is-weekend {
  background: #fafafa;
}

.day-label {
  font-size: 10px;
  color: #909399;
}

.date-label {
  font-size: 11px;
  color: #303133;
}

.gantt-body {
  flex: 1;
  display: flex;
  overflow: auto;
  position: relative;
  align-items: flex-start;
}

.time-labels {
  width: 50px;
  min-width: 50px;
  border-right: 1px solid #e4e7ed;
  background: #fafafa;
  position: sticky;
  left: 0;
  z-index: 10;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
}

.time-label {
  height: 28px;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding-top: 1px;
  font-size: 10px;
  color: #909399;
  border-bottom: 1px solid #ebeef5;
  box-sizing: border-box;
  flex-shrink: 0;
}

.time-label.is-current {
  background: #fff7e6;
  color: #e6a23c;
  font-weight: 600;
}

.gantt-area {
  flex: 1;
  position: relative;
  min-width: fit-content;
}

.grid-lines {
  display: flex;
  position: relative;
}

.grid-column {
  flex: 1;
  min-width: 70px;
  max-width: 120px;
  display: flex;
  flex-direction: column;
  border-right: 1px solid #ebeef5;
}

.grid-column.is-weekend {
  background: #fafafa;
}

.grid-cell {
  height: 28px;
  border-bottom: 1px solid #ebeef5;
  cursor: pointer;
  transition: background-color 0.15s ease;
  box-sizing: border-box;
}

.grid-cell:hover {
  background: rgba(64, 158, 255, 0.08);
}

.grid-cell.is-current-hour {
  background: rgba(230, 162, 60, 0.1);
}

.events-layer {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  pointer-events: none;
}

.day-events {
  position: relative;
  height: 100%;
  pointer-events: auto;
}

.event-bar {
  position: absolute;
  left: 2px;
  right: 2px;
  border-radius: 3px;
  padding: 1px 4px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.15s ease;
  background: #409eff;
  color: #fff;
  font-size: 10px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.15);
  z-index: 1;
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.event-bar:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
  z-index: 20;
  transform: translateY(-1px);
  border-color: rgba(0, 0, 0, 0.15);
}

.event-bar.is-assigned {
  background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
}

.event-bar.is-urgent {
  background: linear-gradient(135deg, #f56c6c 0%, #f78989 100%);
  animation: urgent-pulse 2s ease-in-out infinite;
}

.event-bar.is-high {
  background: linear-gradient(135deg, #e6a23c 0%, #ebb563 100%);
}

@keyframes urgent-pulse {
  0%, 100% {
    box-shadow: 0 1px 3px rgba(245, 108, 108, 0.4);
  }
  50% {
    box-shadow: 0 2px 8px rgba(245, 108, 108, 0.6);
  }
}

.event-title {
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.2;
}

.event-time {
  font-size: 9px;
  opacity: 0.9;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.1;
}

.event-card {
  padding: 10px;
  margin-bottom: 8px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  border-left: 3px solid #409eff;
  background: #f5f7fa;
}

.event-card:hover {
  background: #ecf5ff;
}

.event-card.is-assigned {
  border-left-color: #67c23a;
}

.event-card.is-urgent {
  border-left-color: #f56c6c;
  background: #fef0f0;
}

.event-card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.event-card-title {
  font-weight: 600;
  color: #303133;
  flex: 1;
  font-size: 14px;
}

.event-card-body {
  padding-left: 2px;
}

.event-card-desc {
  color: #606266;
  font-size: 12px;
  margin-bottom: 4px;
}

.event-card-info {
  display: flex;
  flex-direction: column;
  gap: 3px;
  font-size: 11px;
  color: #909399;
}
</style>
