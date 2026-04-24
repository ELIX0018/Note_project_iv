import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

function normalizeUserData(userData) {
  if (!userData) return null
  return {
    id: userData.id || null,
    username: userData.username || '',
    level: userData.level !== undefined ? userData.level : 1,
    experience: userData.experience !== undefined ? userData.experience : 0,
    level_up_exp: userData.level_up_exp !== undefined ? userData.level_up_exp : 2,
    can_level_up: userData.can_level_up !== undefined ? userData.can_level_up : false,
    is_admin: userData.is_admin !== undefined ? userData.is_admin : false,
    created_at: userData.created_at || null
  }
}

export const useUserStore = defineStore('user', () => {
  const user = ref(normalizeUserData(JSON.parse(localStorage.getItem('user') || 'null')))
  const token = ref(localStorage.getItem('token') || '')

  const isLoggedIn = computed(() => !!token.value && !!user.value)

  async function login(username, password) {
    const response = await api.post('/login', { username, password })
    user.value = normalizeUserData(response.data.user)
    token.value = response.data.access_token
    localStorage.setItem('token', token.value)
    localStorage.setItem('user', JSON.stringify(user.value))
    return response.data
  }

  async function register(username, password) {
    const response = await api.post('/register', { username, password })
    return response.data
  }

  function logout() {
    user.value = null
    token.value = ''
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  async function searchUsers(query) {
    const response = await api.get('/users/search', { params: { q: query } })
    return response.data
  }

  async function getMemos() {
    const response = await api.get('/memos')
    return response.data
  }

  async function createMemo(memoData) {
    const response = await api.post('/memos', memoData)
    return response.data
  }

  async function updateMemo(memoId, memoData) {
    const response = await api.put(`/memos/${memoId}`, memoData)
    return response.data
  }

  async function deleteMemo(memoId) {
    const response = await api.delete(`/memos/${memoId}`)
    return response.data
  }

  async function assignMemo(assignData) {
    const response = await api.post('/memos/assign', assignData)
    return response.data
  }

  async function getUserMemos(userId) {
    const response = await api.get(`/memos/user/${userId}`)
    return response.data
  }

  async function getMessages() {
    const response = await api.get('/messages')
    return response.data
  }

  async function getUnreadCount() {
    const response = await api.get('/messages/unread')
    return response.data
  }

  async function sendMessage(messageData) {
    const response = await api.post('/messages/send', messageData)
    return response.data
  }

  async function markMessageRead(messageId) {
    const response = await api.post(`/messages/${messageId}/read`)
    return response.data
  }

  async function acceptTaskRequest(messageId) {
    const response = await api.post(`/messages/${messageId}/accept`)
    return response.data
  }

  async function rejectTaskRequest(messageId, reason = '') {
    const response = await api.post(`/messages/${messageId}/reject`, { reason })
    return response.data
  }

  async function getTasks() {
    const response = await api.get('/tasks')
    return response.data
  }

  async function createTask(taskData) {
    const response = await api.post('/tasks', taskData)
    return response.data
  }

  async function acceptTask(taskId) {
    const response = await api.post(`/tasks/${taskId}/accept`)
    return response.data
  }

  async function getCurrentUser() {
    const response = await api.get('/users/current')
    return response.data
  }

  async function requestLevelUp() {
    const response = await api.post('/users/level-up-request')
    return response.data
  }

  async function getMyLevelUpRequests() {
    const response = await api.get('/users/my-requests')
    return response.data
  }

  async function adminGetAllUsers() {
    const response = await api.get('/admin/users')
    return response.data
  }

  async function adminGetUserMemos(userId) {
    const response = await api.get(`/admin/users/${userId}/memos`)
    return response.data
  }

  async function adminGetLevelUpRequests(status = null) {
    const params = status ? { status } : {}
    const response = await api.get('/admin/level-up-requests', { params })
    return response.data
  }

  async function adminApproveLevelUp(requestId) {
    const response = await api.post(`/admin/level-up-requests/${requestId}/approve`)
    return response.data
  }

  async function adminRejectLevelUp(requestId, reason = '', expDeducted = 0) {
    const response = await api.post(`/admin/level-up-requests/${requestId}/reject`, {
      reason,
      exp_deducted: expDeducted
    })
    return response.data
  }

  function updateUserInStore(userData) {
    user.value = normalizeUserData(userData)
    localStorage.setItem('user', JSON.stringify(user.value))
  }

  return {
    user,
    token,
    isLoggedIn,
    login,
    register,
    logout,
    searchUsers,
    getMemos,
    createMemo,
    updateMemo,
    deleteMemo,
    assignMemo,
    getUserMemos,
    getMessages,
    getUnreadCount,
    sendMessage,
    markMessageRead,
    acceptTaskRequest,
    rejectTaskRequest,
    getTasks,
    createTask,
    acceptTask,
    getCurrentUser,
    requestLevelUp,
    getMyLevelUpRequests,
    adminGetAllUsers,
    adminGetUserMemos,
    adminGetLevelUpRequests,
    adminApproveLevelUp,
    adminRejectLevelUp,
    updateUserInStore
  }
})
