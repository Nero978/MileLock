export default {
  nav: {
    main: '主導覽',
    systemStatus: '系統狀態',
    language: '語言',
  },
  home: {
    title: '里程碑付款託管',
    description: '管理自由接案專案的里程碑、變更單和付款爭議。',
  },
  wallet: {
    title: '錢包',
    connect: '連接 MetaMask',
    connected: '已連接至以太坊 Sepolia 測試網路，請使用 Sepolia ETH。',
    switchToSepolia: '切換至 Sepolia',
    connectionRequired: '請先連接錢包。',
    walletMissing: '請安裝 MetaMask 或其他以太坊瀏覽器錢包。',
    connectionDeclined: '已拒絕連接錢包。',
    connectionFailed: '無法連接錢包。',
    enableTestnets: '請在 MetaMask 中顯示測試網路，然後選擇 Sepolia。',
    switchFailed: '無法切換網路，請在 MetaMask 中選擇 Sepolia。',
  },
  deployment: {
    title: 'Sepolia 合約',
    release: '發布版本 {version}',
    loading: '正在載入部署資訊…',
    unavailable: '目前沒有已部署的合約位址。',
    contracts: {
      ProjectRegistry: '專案登記',
      MilestoneEscrow: '里程碑託管',
      ChangeOrderManager: '變更單管理',
      DisputeResolution: '爭議處理',
    },
  },
  status: {
    title: '系統狀態',
    api: 'API',
    checking: '正在檢查…',
    online: '上線',
    unexpected: '回應異常',
    unavailable: '無法使用',
    retry: '重新檢查',
  },
}
