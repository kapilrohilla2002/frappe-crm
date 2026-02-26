import { io } from 'socket.io-client'
import { socketio_port } from '../../../../sites/common_site_config.json'
import { getCachedListResource, getCachedResource } from 'frappe-ui'
import { globalStore } from '@/stores/global'

export function initSocket() {
  let host = window.location.hostname
  let siteName = window.site_name
  let port = window.location.port ? `:${socketio_port}` : ''
  let protocol = port ? 'http' : 'https'
  let url = `${protocol}://${host}${port}/${siteName}`

  let socket = io(url, {
    withCredentials: true,
    reconnectionAttempts: 5,
  })
  socket.on('refetch_resource', (data) => {
    if (data.cache_key) {
      let resource =
        getCachedResource(data.cache_key) ||
        getCachedListResource(data.cache_key)
      if (resource) {
        resource.reload()
      }
    }
  })

  socket.on('smartflo.call_connected', (data) => {
    console.log("Call connected", data)
    globalStore().showSmartfloCallPopup(data)
  })

  socket.on('smartflo.call_disconnected', (data) => {
    console.log("Call disconnected", data)
    globalStore().showSmartfloCallDisconnected(data)
  })

  socket.on('smartflo.call_disposed', (data) => {
    console.log("Call disposed", data)
    globalStore().showSmartfloCallDisposed(data)
    if (data?.call_id) {
      const cacheKey = ['call_log', data.call_id]
      const resource =
        getCachedResource(cacheKey) || getCachedListResource(cacheKey)
      if (resource) resource.reload()
    }
  })
  return socket
}
