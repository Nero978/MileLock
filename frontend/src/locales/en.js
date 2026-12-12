export default {
  nav: {
    main: 'Main navigation',
    systemStatus: 'System status',
    language: 'Language',
  },
  home: {
    title: 'Milestone escrow',
    description: 'Manage freelance milestones, change orders, and payment disputes.',
  },
  wallet: {
    title: 'Wallet',
    connect: 'Connect MetaMask',
    connected: 'Connected to Ethereum Sepolia. Use Sepolia ETH.',
    switchToSepolia: 'Switch to Sepolia',
    connectionRequired: 'Wallet access requires a connection.',
    walletMissing: 'Install MetaMask or another Ethereum browser wallet to connect.',
    connectionDeclined: 'Wallet connection declined.',
    connectionFailed: 'Could not connect to the wallet.',
    enableTestnets: 'Enable test networks in MetaMask and select Sepolia.',
    switchFailed: 'Could not switch networks. Select Sepolia in MetaMask.',
  },
  deployment: {
    title: 'Sepolia contracts',
    release: 'Release {version}',
    loading: 'Loading deployment…',
    unavailable: 'No deployed addresses are available.',
    contracts: {
      ProjectRegistry: 'Project Registry',
      MilestoneEscrow: 'Milestone Escrow',
      ChangeOrderManager: 'Change Order Manager',
      DisputeResolution: 'Dispute Resolution',
    },
  },
  status: {
    title: 'System status',
    api: 'API',
    checking: 'Checking…',
    online: 'Online',
    unexpected: 'Unexpected response',
    unavailable: 'Unavailable',
    retry: 'Check again',
  },
}
