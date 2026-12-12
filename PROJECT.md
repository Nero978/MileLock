# MileLock

*Milestone Escrow with Change Orders and Dispute Resolution*

**MileLock**，一个面向小企业和自由职业者的**里程碑付款托管 DApp**。客户按里程碑预存款项，服务方提交交付，客户验收后放款。项目中途加需求、改期限或加价时，双方可以确认变更单。遇到验收或付款争议时，由项目开始时约定的仲裁员裁决，合约按结果放款、退款或分账。

## 要解决的问题

用聊天记录、共享文档和转账凭证管理小项目时，双方要来回核对**哪一版条款有效、款项是否到位、谁该做下一步**。MileLock 把双方确认的条款、托管状态和结算结果记录在链上，让客户和服务方都能独立核对，并由合约按约定条件执行资金操作。

## 技术栈和合约

- **Vue 3 + MetaMask** 做前端和钱包交互，由用户签署链上交易。
- **FastAPI + MySQL** 管理项目说明、交付文件链接、证据访问权限，以及供前端查询的交易时间线。
- **Solidity + Remix** 编写并部署四个相互交互的合约。`ProjectRegistry` 管理项目和条款，`MilestoneEscrow` 托管和结算资金，`ChangeOrderManager` 管理双方确认的变更，`DisputeResolution` 管理争议和裁决。
- **公有云部署**提供可访问的应用 URL，同时提交合约部署详情和测试报告。
