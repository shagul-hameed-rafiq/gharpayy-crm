import React, { useState, useEffect } from 'react';
import {
  Layout, Menu, Table, Card, Row, Col, Statistic,
  Button, Modal, Form, Input, Select, Tag,
  Timeline, Calendar, DatePicker, Space, Typography, message,
  Spin, Badge, List
} from 'antd';
import {
  DashboardOutlined, TeamOutlined, PlusOutlined,
  AppstoreOutlined, CalendarOutlined
} from '@ant-design/icons';
import dayjs from 'dayjs';
import * as api from './services/api';

const { Header, Content, Sider } = Layout;
const { Title, Text } = Typography;

const STAGES = [
  "New Lead", "Contacted", "Requirement Collected",
  "Property Suggested", "Visit Scheduled", "Visit Completed",
  "Booked", "Lost"
];

const App: React.FC = () => {
  const [view, setView] = useState('dashboard');
  const [summary, setSummary] = useState<any>(null);
  const [leads, setLeads] = useState<any[]>([]);
  const [agents, setAgents] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  // Modal controls
  const [isAddLeadModalOpen, setIsAddLeadModalOpen] = useState(false);
  const [isLeadDetailModalOpen, setIsLeadDetailModalOpen] = useState(false);
  const [selectedLeadId, setSelectedLeadId] = useState<number | null>(null);
  const [leadDetail, setLeadDetail] = useState<any>(null);
  const [isVisitModalOpen, setIsVisitModalOpen] = useState(false);

  const [form] = Form.useForm();
  const [visitForm] = Form.useForm();

  const loadData = async () => {
    setLoading(true);
    try {
      const [sumRes, leadRes, agentRes] = await Promise.all([
        api.getDashboardSummary(),
        api.getLeads(),
        api.getAgents()
      ]);
      setSummary(sumRes.data);
      setLeads(leadRes.data);
      setAgents(agentRes.data);
    } catch (err) {
      message.error("Failed to load data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleAddLead = async (values: any) => {
    try {
      await api.createLead(values);
      message.success("Lead created and auto-assigned!");
      setIsAddLeadModalOpen(false);
      form.resetFields();
      loadData();
    } catch (err) {
      message.error("Validation error or server issue");
    }
  };

  const handleStageChange = async (leadId: number, stage: string) => {
    try {
      await api.updateStage(leadId, { stage, actor: "Agent Rahul", note: `Moved to ${stage}` });
      message.success(`Status updated to ${stage}`);
      loadData();
      if (isLeadDetailModalOpen) handleViewDetails(leadId);
    } catch (err) {
      message.error("Failed to update stage");
    }
  };

  const handleScheduleVisit = async (values: any) => {
    try {
      await api.createVisit({
        ...values,
        lead_id: selectedLeadId,
        visit_start: values.visit_start.toISOString()
      });
      message.success("Visit scheduled!");
      setIsVisitModalOpen(false);
      visitForm.resetFields();
      loadData();
    } catch (err) {
      message.error("Failed to schedule visit");
    }
  };

  const handleViewDetails = async (id: number) => {
    setLoading(true);
    try {
      const res = await api.getLeadDetail(id);
      setLeadDetail(res.data);
      setSelectedLeadId(id);
      setIsLeadDetailModalOpen(true);
    } catch (err) {
      message.error("Could not fetch lead details");
    } finally {
      setLoading(false);
    }
  };

  const handleManualAssign = async (leadId: number, agentId: number) => {
    try {
      await api.assignLead(leadId, agentId);
      message.success("Lead reassigned successfully");
      loadData();
      if (isLeadDetailModalOpen) handleViewDetails(leadId);
    } catch (err) {
      message.error("Failed to reassign lead");
    }
  };

  const dashboardView = () => (
    <div style={{ padding: '24px' }}>
      <Row gutter={16}>
        <Col span={6}>
          <Card style={{ background: '#e6f7ff' }}>
            <Statistic title="Total Leads" value={summary?.total_leads} prefix={<TeamOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card style={{ background: '#fff7e6' }}>
            <Statistic title="Visits Today" value={summary?.visits_today} prefix={<CalendarOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card style={{ background: '#f6ffed' }}>
            <Statistic title="Bookings" value={summary?.booked} prefix={<AppstoreOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card style={{ background: '#fff1f0' }}>
            <Statistic title="Conversion Rate" value={`${summary?.total_leads ? ((summary.booked / summary.total_leads) * 100).toFixed(1) : 0}%`} />
          </Card>
        </Col>
      </Row>

      <Row gutter={16} style={{ marginTop: '24px' }}>
        <Col span={12}>
          <Card title="Leads by Stage">
            {STAGES.map(stage => (
              <div key={stage} style={{ marginBottom: 12 }}>
                <Text strong>{stage}: </Text>
                <Text>{summary?.by_stage?.[stage] || 0}</Text>
              </div>
            ))}
          </Card>
        </Col>
        <Col span={12}>
          <Card title="Recent Activity">
            <List
              dataSource={leads.slice(0, 5)}
              renderItem={item => (
                <List.Item>
                  <Space direction="vertical" size={0}>
                    <Text>{item.name} auto-assigned to {item.assigned_agent_name}</Text>
                    <Tag color="blue">{item.status}</Tag>
                  </Space>
                </List.Item>
              )}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );

  const leadsTableView = () => {
    const columns = [
      { title: 'Name', dataIndex: 'name', key: 'name' },
      { title: 'Phone', dataIndex: 'phone', key: 'phone' },
      { title: 'Source', dataIndex: 'source', key: 'source', render: (s: string) => <Tag>{s}</Tag> },
      {
        title: 'Status',
        dataIndex: 'status',
        key: 'status',
        render: (status: string) => <Badge status="processing" text={status} />
      },
      { title: 'Agent', dataIndex: 'assigned_agent_name', key: 'agent' },
      {
        title: 'Actions',
        key: 'action',
        render: (_: any, record: any) => (
          <Space size="middle">
            <Button type="link" onClick={() => handleViewDetails(record.id)}>View</Button>
            <Select
              defaultValue={record.status}
              style={{ width: 140 }}
              onChange={(val) => handleStageChange(record.id, val)}
              options={STAGES.map(s => ({ label: s, value: s }))}
            />
          </Space>
        ),
      },
    ];

    return (
      <div style={{ padding: '24px' }}>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
          <Title level={4}>Leads Management</Title>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsAddLeadModalOpen(true)}>
            Capture New Lead
          </Button>
        </div>
        <Table
          columns={columns}
          dataSource={leads}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 8 }}
        />
      </div>
    );
  };

  const kanbanView = () => (
    <div style={{ padding: '24px', overflowX: 'auto', display: 'flex' }}>
      {STAGES.map(stage => (
        <div key={stage} style={{ minWidth: 280, width: 280, marginRight: 16 }}>
          <Card title={`${stage} (${leads.filter(l => l.status === stage).length})`} headStyle={{ background: '#fafafa' }}>
            {leads.filter(l => l.status === stage).map(lead => (
              <Card
                key={lead.id}
                size="small"
                style={{ marginBottom: 12, cursor: 'pointer' }}
                onClick={() => handleViewDetails(lead.id)}
              >
                <Text strong>{lead.name}</Text><br />
                <Text type="secondary">{lead.phone}</Text><br />
                <Badge status="default" text={lead.assigned_agent_name} />
              </Card>
            ))}
          </Card>
        </div>
      ))}
    </div>
  );

  const menuItems = [
    { key: 'dashboard', icon: <DashboardOutlined />, label: 'Dashboard' },
    { key: 'leads', icon: <TeamOutlined />, label: 'Leads List' },
    { key: 'kanban', icon: <AppstoreOutlined />, label: 'Pipeline Board' },
    { key: 'visits', icon: <CalendarOutlined />, label: 'Visit Scheduler' },
  ];

  return (
    <Layout style={{ minHeight: '100vh', background: '#f0f2f5' }}>
      <Sider collapsible width={220}>
        <div className="logo" style={{ height: 32, margin: 16, background: 'linear-gradient(90deg, #1890ff, #001529)', textAlign: 'center', color: 'white', lineHeight: '32px', borderRadius: 6 }}>
          GHARPAYY
        </div>
        <Menu
          theme="dark"
          selectedKeys={[view]}
          mode="inline"
          items={menuItems}
          onClick={({ key }) => setView(key)}
        />
      </Sider>
      <Layout className="site-layout" style={{ background: '#f0f2f5' }}>
        <Header style={{ background: '#fff', padding: '0 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid #e8e8e8' }}>
          <Title level={4} style={{ margin: 0, color: '#001529' }}>Gharpayy CRM — MVP</Title>
          <Tag style={{ borderRadius: 12, paddingLeft: 12, paddingRight: 12, background: '#f5f5f5', color: '#8c8c8c', border: 'none' }}>
            Demo Mode
          </Tag>
        </Header>
        <Content style={{ margin: '16px', borderRadius: 8 }}>
          {view === 'dashboard' && dashboardView()}
          {view === 'leads' && leadsTableView()}
          {view === 'kanban' && kanbanView()}
          {view === 'visits' && (
            <Card style={{ margin: 24, borderRadius: 8 }}>
              <Title level={4}>Visit Scheduler</Title>
              <Calendar onPanelChange={() => { }} />
            </Card>
          )}
        </Content>
      </Layout>


      {/* Add Lead Modal */}
      <Modal
        title="Capture New Lead"
        open={isAddLeadModalOpen}
        onCancel={() => setIsAddLeadModalOpen(false)}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleAddLead}>
          <Form.Item name="name" label="Full Name" rules={[{ required: true }]}>
            <Input placeholder="John Doe" />
          </Form.Item>
          <Form.Item name="phone" label="Phone Number" rules={[{ required: true }]}>
            <Input placeholder="9876543210" />
          </Form.Item>
          <Form.Item name="source" label="Source" initialValue="webform">
            <Select options={[
              { label: 'Web Form', value: 'webform' },
              { label: 'WhatsApp', value: 'whatsapp' },
              { label: 'Calendly', value: 'calendly' }
            ]} />
          </Form.Item>
          <Form.Item name="email" label="Email">
            <Input placeholder="john@example.com" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>Submit Lead</Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* Lead Detail Modal */}
      <Modal
        title={`Lead: ${leadDetail?.lead?.name}`}
        open={isLeadDetailModalOpen}
        onCancel={() => setIsLeadDetailModalOpen(false)}
        width={800}
        footer={[
          <Button key="visit" type="primary" onClick={() => setIsVisitModalOpen(true)}>
            Schedule Visit
          </Button>,
          <Button key="close" onClick={() => setIsLeadDetailModalOpen(false)}>Close</Button>
        ]}
      >
        {loading ? <Spin /> : (
          <Row gutter={24}>
            <Col span={10}>
              <Card title="Details" size="small">
                <p><strong>Status:</strong> <Tag color="orange">{leadDetail?.lead?.status}</Tag></p>
                <p><strong>Source:</strong> {leadDetail?.lead?.source}</p>
                <p><strong>Agent:</strong> {leadDetail?.lead?.assigned_agent_name}</p>
                <p><strong>Phone:</strong> {leadDetail?.lead?.phone}</p>
                <p><strong>Created:</strong> {dayjs(leadDetail?.lead?.created_at).format('DD MMM YYYY')}</p>
                <div style={{ marginTop: 16 }}>
                  <Text strong>Reassign Agent:</Text>
                  <Select
                    style={{ width: '100%', marginTop: 8 }}
                    defaultValue={leadDetail?.lead?.assigned_agent_id}
                    onChange={(val) => handleManualAssign(leadDetail?.lead?.id, val)}
                    options={agents.map((a: any) => ({ label: a.name, value: a.id }))}
                  />
                </div>
              </Card>
            </Col>
            <Col span={14}>
              <Title level={5}>Activity Timeline</Title>
              <Timeline
                items={leadDetail?.activities?.map((a: any) => ({
                  children: (
                    <>
                      <Text strong>{a.type.toUpperCase()}</Text> by {a.actor}<br />
                      <Text type="secondary">{dayjs(a.created_at).format('HH:mm - DD MMM')}</Text><br />
                      <Text italic>{a.payload.note || JSON.stringify(a.payload)}</Text>
                    </>
                  )
                }))}
              />
            </Col>
          </Row>
        )}
      </Modal>

      {/* Visit Modal */}
      <Modal
        title="Schedule Property Visit"
        open={isVisitModalOpen}
        onCancel={() => setIsVisitModalOpen(false)}
        footer={null}
      >
        <Form form={visitForm} layout="vertical" onFinish={handleScheduleVisit}>
          <Form.Item name="property_name" label="Property Name" rules={[{ required: true }]}>
            <Input placeholder="Whitefield PG - Tower A" />
          </Form.Item>
          <Form.Item name="visit_start" label="Visit Date & Time" rules={[{ required: true }]}>
            <DatePicker showTime style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>Confirm Visit</Button>
          </Form.Item>
        </Form>
      </Modal>
    </Layout>
  );
};

export default App;