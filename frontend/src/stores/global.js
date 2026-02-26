import { defineStore } from 'pinia'
import { getCurrentInstance } from 'vue'

export const globalStore = defineStore('crm-global', () => {
  const app = getCurrentInstance()
  const { $dialog, $socket } = app.appContext.config.globalProperties

  let callMethod = () => { }
  let showSmartfloCallPopupFn = () => { }
  let showSmartfloCallDisconnectedFn = () => { }
  let showSmartfloCallDisposedFn = () => { }
  function setMakeCall(value) {
    callMethod = value
  }

  function makeCall(number) {
    callMethod(number)
  }

  function setShowSmartfloCallPopup(fn) {
    showSmartfloCallPopupFn = fn || (() => { })
  }

  function showSmartfloCallPopup(data) {
    showSmartfloCallPopupFn(data)
  }

  function showSmartfloCallDisconnected(data) {
    showSmartfloCallDisconnectedFn(data)
  }

  function setShowSmartfloCallDisconnected(fn) {
    showSmartfloCallDisconnectedFn = fn || (() => { })
  }

  function setShowSmartfloCallDisposed(fn) {
    showSmartfloCallDisposedFn = fn || (() => { })
  }

  function showSmartfloCallDisposed(data) {
    showSmartfloCallDisposedFn(data)
  }

  return {
    $dialog,
    $socket,
    makeCall,
    setMakeCall,
    setShowSmartfloCallPopup,
    showSmartfloCallPopup,
    setShowSmartfloCallDisconnected,
    showSmartfloCallDisconnected,
    setShowSmartfloCallDisposed,
    showSmartfloCallDisposed,
  }
})
