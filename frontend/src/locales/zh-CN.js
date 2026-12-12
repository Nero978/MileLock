export default {
  nav: {
    main: '主导航',
    systemStatus: '系统状态',
    language: '语言',
  },
  home: {
    title: '里程碑付款托管',
    description: '管理自由职业项目的里程碑、变更单和付款争议。',
  },
  wallet: {
    title: '钱包',
    connect: '连接 MetaMask',
    connected: '已连接到以太坊 Sepolia 测试网，请使用 Sepolia ETH。',
    switchToSepolia: '切换到 Sepolia',
    connectionRequired: '请先连接钱包。',
    walletMissing: '请安装 MetaMask 或其他以太坊浏览器钱包。',
    connectionDeclined: '已拒绝连接钱包。',
    connectionFailed: '无法连接钱包。',
    enableTestnets: '请在 MetaMask 中显示测试网络，然后选择 Sepolia。',
    switchFailed: '无法切换网络，请在 MetaMask 中选择 Sepolia。',
  },
  deployment: {
    title: 'Sepolia 合约',
    release: '发布版本 {version}',
    loading: '正在加载部署信息…',
    unavailable: '暂无已部署的合约地址。',
    contracts: {
      ProjectRegistry: '项目登记',
      MilestoneEscrow: '里程碑托管',
      ChangeOrderManager: '变更单管理',
      DisputeResolution: '争议处理',
    },
  },
  status: {
    title: '系统状态',
    api: 'API',
    checking: '正在检查…',
    online: '在线',
    unexpected: '返回结果异常',
    unavailable: '不可用',
    retry: '重新检查',
  },
}
