-- =====================================================
-- 食品加工厂 ERP 系统 - 数据库完整初始化脚本
-- 执行环境：Supabase SQL Editor
-- 执行时间：约 30-60 秒
-- =====================================================

-- 1. 启用必要扩展
create extension if not exists "uuid-ossp";
create extension if not exists "pg_cron";

-- =====================================================
-- 2. 创建基础数据表
-- =====================================================

-- 2.1 商品表 (products)
create table products (
    id uuid default uuid_generate_v4() primary key,
    name text not null unique,
    spec text,
    unit_base text default '件',
    unit_sub text default '罐',
    conversion_rate int default 12,
    cost_price numeric(10,2) default 0,
    price_vip numeric(10,2) default 0,
    price_regular numeric(10,2) default 0,
    price_guest numeric(10,2) default 0,
    min_stock int default 50,
    is_active boolean default true,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

-- 2.2 库存表 (inventory)
create table inventory (
    product_id uuid references products(id) on delete cascade primary key,
    quantity_base numeric(12,2) default 0,
    quantity_sub numeric(12,2) default 0,
    reserved numeric(12,2) default 0,
    last_updated timestamptz default now()
);

-- 2.3 客户表 (customers)
create table customers (
    id uuid default uuid_generate_v4() primary key,
    name text not null,
    contact_person text,
    phone text,
    address text,
    latitude numeric(10,8),
    longitude numeric(11,8),
    level text default 'regular' check (level in ('vip', 'regular', 'guest')),
    credit_limit numeric(10,2) default 0,
    balance numeric(10,2) default 0,
    is_active boolean default true,
    created_at timestamptz default now()
);

-- 2.4 订单主表 (orders)
create table orders (
    id uuid default uuid_generate_v4() primary key,
    order_no text unique not null,
    customer_id uuid references customers(id),
    order_date date default current_date,
    delivery_date date,
    total_amount numeric(12,2) default 0,
    paid_amount numeric(12,2) default 0,
    discount_amount numeric(12,2) default 0,
    extra_cost numeric(12,2) default 0,
    payment_method text check (payment_method in ('wechat', 'alipay', 'cash', 'credit', 'mixed')),
    payment_status text default 'unpaid' check (payment_status in ('unpaid', 'partial', 'paid')),
    order_status text default 'pending' check (order_status in ('pending', 'confirmed', 'packing', 'shipping', 'delivered', 'cancelled')),
    is_gift_order boolean default false,
    notes text,
    created_by uuid references auth.users(id),
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

-- 2.5 订单明细表 (order_items)
create table order_items (
    id uuid default uuid_generate_v4() primary key,
    order_id uuid references orders(id) on delete cascade,
    product_id uuid references products(id),
    quantity_base int default 0,
    quantity_sub int default 0,
    unit_price numeric(10,2),
    item_type text default 'sale' check (item_type in ('sale', 'gift', 'sample')),
    subtotal numeric(12,2),
    created_at timestamptz default now()
);

-- 2.6 原材料表 (materials)
create table materials (
    id uuid default uuid_generate_v4() primary key,
    name text not null unique,
    category text check (category in ('main', 'auxiliary', 'packaging')),
    unit text default 'kg',
    current_stock numeric(12,2) default 0,
    min_stock numeric(12,2) default 0,
    avg_cost numeric(10,2) default 0,
    supplier_info jsonb,
    is_active boolean default true,
    created_at timestamptz default now()
);

-- 2.7 原料入库记录 (material_inbound)
create table material_inbound (
    id uuid default uuid_generate_v4() primary key,
    material_id uuid references materials(id),
    inbound_date date default current_date,
    quantity numeric(12,2) not null,
    unit_price numeric(10,2),
    total_amount numeric(12,2),
    supplier text,
    batch_no text,
    created_by uuid references auth.users(id),
    created_at timestamptz default now()
);

-- 2.8 原料领用记录 (material_outbound)
create table material_outbound (
    id uuid default uuid_generate_v4() primary key,
    material_id uuid references materials(id),
    outbound_date date default current_date,
    quantity numeric(12,2) not null,
    purpose text check (purpose in ('production', 'waste', 'other')),
    related_order_id uuid references orders(id),
    created_by uuid references auth.users(id),
    created_at timestamptz default now()
);

-- 2.9 员工表 (employees)
create table employees (
    id uuid default uuid_generate_v4() primary key,
    user_id uuid references auth.users(id) unique,
    name text not null,
    phone text,
    role text default 'staff' check (role in ('super_admin', 'admin', 'staff', 'viewer')),
    department text,
    salary_base numeric(10,2),
    is_active boolean default true,
    hired_date date,
    created_at timestamptz default now()
);

-- 2.10 工资记录 (payroll)
create table payroll (
    id uuid default uuid_generate_v4() primary key,
    employee_id uuid references employees(id),
    month date not null,
    base_salary numeric(10,2),
    bonus numeric(10,2) default 0,
    deduction numeric(10,2) default 0,
    social_insurance numeric(10,2) default 0,
    net_salary numeric(10,2),
    is_paid boolean default false,
    paid_date date,
    created_at timestamptz default now()
);

-- 2.11 系统日志 (system_logs)
create table system_logs (
    id uuid default uuid_generate_v4() primary key,
    user_id uuid references auth.users(id),
    action text not null,
    table_name text,
    record_id uuid,
    old_value jsonb,
    new_value jsonb,
    ip_address text,
    created_at timestamptz default now()
);

-- 2.12 用户手机号绑定表 (user_phones)
create table user_phones (
    id uuid default uuid_generate_v4() primary key,
    user_id uuid references auth.users(id) unique,
    phone text not null unique,
    verified boolean default false,
    verified_at timestamptz,
    created_at timestamptz default now()
);

-- =====================================================
-- 3. 创建索引
-- =====================================================

create index idx_orders_customer on orders(customer_id);
create index idx_orders_date on orders(order_date);
create index idx_orders_status on orders(order_status);
create index idx_orders_payment on orders(payment_status);
create index idx_order_items_order on order_items(order_id);
create index idx_order_items_product on order_items(product_id);
create index idx_inventory_product on inventory(product_id);
create index idx_material_inbound_date on material_inbound(inbound_date);
create index idx_material_outbound_date on material_outbound(outbound_date);
create index idx_employees_role on employees(role);
create index idx_employees_user on employees(user_id);
create index idx_payroll_month on payroll(month);
create index idx_user_phones_phone on user_phones(phone);

-- =====================================================
-- 4. 创建视图
-- =====================================================

create or replace view v_inventory_summary as
select 
    p.id,
    p.name,
    p.spec,
    p.unit_base,
    p.unit_sub,
    p.conversion_rate,
    i.quantity_base,
    i.quantity_sub,
    i.reserved,
    (i.quantity_base - i.reserved) as available_base,
    (i.quantity_base * p.conversion_rate + i.quantity_sub) as total_sub_units,
    p.min_stock,
    case when (i.quantity_base - i.reserved) <= p.min_stock then true else false end as is_low_stock
from products p
left join inventory i on p.id = i.product_id
where p.is_active = true;

create or replace view v_order_summary as
select 
    o.id,
    o.order_no,
    o.order_date,
    c.name as customer_name,
    c.level as customer_level,
    o.total_amount,
    o.paid_amount,
    (o.total_amount - o.paid_amount) as unpaid_amount,
    o.payment_status,
    o.order_status,
    o.created_at
from orders o
left join customers c on o.customer_id = c.id
where o.order_status != 'cancelled';

create or replace view v_business_summary as
select 
    date_trunc('month', order_date) as month,
    count(*) as order_count,
    sum(total_amount) as total_revenue,
    sum(paid_amount) as total_paid,
    sum(total_amount - paid_amount) as total_unpaid,
    sum(extra_cost) as total_extra_cost
from orders
where order_status != 'cancelled'
group by date_trunc('month', order_date)
order by month desc;

create or replace view v_employee_info as
select 
    e.id,
    e.user_id,
    e.name,
    e.phone,
    e.role,
    e.department,
    e.salary_base,
    e.is_active,
    e.hired_date,
    u.email,
    u.created_at as user_created
from employees e
left join auth.users u on e.user_id = u.id;

-- =====================================================
-- 5. 创建函数
-- =====================================================

create or replace function generate_order_no()
returns text as $$
declare
    new_no text;
begin
    select 'XS-' || to_char(current_date, 'YYYYMMDD') || '-' || 
           lpad((count(*) + 1)::text, 3, '0')
    into new_no
    from orders
    where order_date = current_date;
    return new_no;
end;
$$ language plpgsql;

create or replace function reduce_inventory(
    p_product_id uuid,
    p_qty_base int,
    p_qty_sub int
)
returns boolean as $$
declare
    v_conv_rate int;
begin
    select conversion_rate into v_conv_rate from products where id = p_product_id;
    
    update inventory
    set 
        quantity_base = greatest(0, quantity_base - p_qty_base),
        quantity_sub = greatest(0, quantity_sub - p_qty_sub),
        last_updated = now()
    where product_id = p_product_id;
    
    return true;
end;
$$ language plpgsql;

create or replace function add_inventory(
    p_product_id uuid,
    p_qty_base int,
    p_qty_sub int
)
returns boolean as $$
declare
    v_conv_rate int;
    v_extra_base int;
begin
    select conversion_rate into v_conv_rate from products where id = p_product_id;
    
    v_extra_base := p_qty_sub / v_conv_rate;
    p_qty_sub := p_qty_sub % v_conv_rate;
    p_qty_base := p_qty_base + v_extra_base;
    
    insert into inventory (product_id, quantity_base, quantity_sub)
    values (p_product_id, p_qty_base, p_qty_sub)
    on conflict (product_id)
    do update set
        quantity_base = inventory.quantity_base + p_qty_base,
        quantity_sub = inventory.quantity_sub + p_qty_sub,
        last_updated = now();
    
    return true;
end;
$$ language plpgsql;

create or replace function get_user_role(p_user_id uuid)
returns text as $$
declare
    v_role text;
begin
    select role into v_role from employees where user_id = p_user_id;
    return coalesce(v_role, 'viewer');
end;
$$ language plpgsql;

create or replace function check_user_permission(p_required_role text)
returns boolean as $$
declare
    v_user_role text;
begin
    select get_user_role(auth.uid()) into v_user_role;
    
    case p_required_role
        when 'viewer' then return true;
        when 'staff' then return v_user_role in ('staff', 'admin', 'super_admin');
        when 'admin' then return v_user_role in ('admin', 'super_admin');
        when 'super_admin' then return v_user_role = 'super_admin';
        else return false;
    end case;
end;
$$ language plpgsql;

-- =====================================================
-- 6. 创建触发器
-- =====================================================

create or replace function trg_set_order_no()
returns trigger as $$
begin
    if NEW.order_no is null then
        NEW.order_no := generate_order_no();
    end if;
    return NEW;
end;
$$ language plpgsql;

create trigger before_order_insert
    before insert on orders
    for each row
    execute function trg_set_order_no();

create or replace function trg_order_confirmed()
returns trigger as $$
begin
    if NEW.order_status = 'confirmed' and OLD.order_status != 'confirmed' then
        perform reduce_inventory(oi.product_id, oi.quantity_base, oi.quantity_sub)
        from order_items oi
        where oi.order_id = NEW.id and oi.item_type = 'sale';
    end if;
    return NEW;
end;
$$ language plpgsql;

create trigger after_order_status_change
    after update on orders
    for each row
    execute function trg_order_confirmed();

create or replace function trg_update_timestamp()
returns trigger as $$
begin
    NEW.updated_at = now();
    return NEW;
end;
$$ language plpgsql;

create trigger before_products_update before update on products for each row execute function trg_update_timestamp();
create trigger before_orders_update before update on orders for each row execute function trg_update_timestamp();

-- =====================================================
-- 7. Row Level Security (RLS)
-- =====================================================

alter table products enable row level security;
alter table inventory enable row level security;
alter table customers enable row level security;
alter table orders enable row level security;
alter table order_items enable row level security;
alter table materials enable row level security;
alter table material_inbound enable row level security;
alter table material_outbound enable row level security;
alter table employees enable row level security;
alter table payroll enable row level security;
alter table system_logs enable row level security;
alter table user_phones enable row level security;

-- 商品表策略
create policy "认证用户可读商品" on products for select using (auth.role() = 'authenticated');
create policy "管理员可写商品" on products for all using (check_user_permission('admin'));

-- 库存表策略
create policy "认证用户可读库存" on inventory for select using (auth.role() = 'authenticated');
create policy "管理员可写库存" on inventory for all using (check_user_permission('admin'));

-- 客户表策略
create policy "认证用户可读客户" on customers for select using (auth.role() = 'authenticated');
create policy "管理员可写客户" on customers for all using (check_user_permission('admin'));

-- 订单表策略
create policy "认证用户可读订单" on orders for select using (auth.role() = 'authenticated');
create policy "员工可创建订单" on orders for insert using (check_user_permission('staff'));
create policy "管理员可写订单" on orders for update using (check_user_permission('admin'));
create policy "管理员可删除订单" on orders for delete using (check_user_permission('admin'));

-- 订单明细策略
create policy "认证用户可读订单明细" on order_items for select using (auth.role() = 'authenticated');
create policy "员工可创建订单明细" on order_items for insert using (check_user_permission('staff'));

-- 原材料表策略
create policy "认证用户可读材料" on materials for select using (auth.role() = 'authenticated');
create policy "管理员可写材料" on materials for all using (check_user_permission('admin'));

-- 员工表策略
create policy "认证用户可读员工" on employees for select using (auth.role() = 'authenticated');
create policy "超级管理员可写员工" on employees for all using (check_user_permission('super_admin'));

-- 用户手机号策略
create policy "用户可读自己手机号" on user_phones for select using (auth.uid() = user_id);
create policy "用户可更新自己手机号" on user_phones for update using (auth.uid() = user_id);
create policy "用户可插入自己手机号" on user_phones for insert using (auth.uid() = user_id);

-- =====================================================
-- 8. 创建初始超级管理员账号
-- =====================================================

-- 注意：以下密码 'Admin@123456' 是初始密码，首次登录后请修改
-- 由于 Supabase Auth 需要通过 API 创建用户，这里先创建员工记录关联
-- 实际管理员账号需要通过 Supabase 控制台或 API 创建

-- 插入初始测试数据
insert into products (name, spec, unit_base, unit_sub, conversion_rate, cost_price, price_vip, price_regular, price_guest, min_stock) values
('香脆花生', '5 斤装', '件', '罐', 12, 280.00, 300.00, 335.00, 360.00, 50),
('菜脯粒', '10 斤装', '件', '包', 6, 60.00, 70.00, 80.00, 90.00, 30),
('花生油', '5L 装', '桶', '瓶', 4, 80.00, 95.00, 110.00, 120.00, 20),
('白萝卜干', '8 斤装', '件', '袋', 8, 45.00, 55.00, 65.00, 75.00, 40),
('姜糖', '2 斤装', '件', '盒', 10, 35.00, 42.00, 50.00, 58.00, 60);

insert into inventory (product_id, quantity_base, quantity_sub)
select id, 100, 0 from products;

insert into customers (name, contact_person, phone, address, level, credit_limit) values
('李记食品店', '李老板', '13800138001', '汕头市金平区 XX 路 1 号', 'vip', 50000),
('张三超市', '张三', '13800138002', '汕头市龙湖区 XX 路 2 号', 'regular', 20000),
('王五批发', '王五', '13800138003', '汕头市澄海区 XX 路 3 号', 'regular', 15000),
('赵六便利店', '赵六', '13800138004', '汕头市潮阳区 XX 路 4 号', 'guest', 0);

insert into materials (name, category, unit, current_stock, min_stock, avg_cost) values
('花生仁', 'main', 'kg', 500, 100, 6.50),
('白糖', 'main', 'kg', 300, 50, 4.20),
('花生油', 'main', 'L', 200, 50, 15.00),
('白萝卜', 'main', 'kg', 400, 80, 2.50),
('生姜', 'main', 'kg', 150, 30, 8.00),
('包装袋', 'packaging', '个', 2000, 500, 0.50),
('纸箱', 'packaging', '个', 500, 100, 1.50);

-- =====================================================
-- 9. 创建初始管理员账号说明
-- =====================================================

-- 【重要】超级管理员账号创建步骤：
-- 1. 在 Supabase 控制台 → Authentication → Users
-- 2. 点击 "Add user" → "Create new user"
-- 3. 填写邮箱：admin@foodfactory.com
-- 4. 填写密码：Admin@123456 (首次登录后请修改)
-- 5. 复制创建的 user_id
-- 6. 在 SQL Editor 执行以下命令（替换 YOUR_USER_ID）：

/*
insert into employees (user_id, name, phone, role, department, salary_base, is_active, hired_date)
values ('YOUR_USER_ID', '系统管理员', '13800000000', 'super_admin', '管理部', 10000.00, true, current_date);

insert into user_phones (user_id, phone, verified, verified_at)
values ('YOUR_USER_ID', '13800000000', true, now());
*/

-- =====================================================
-- 脚本执行完成！
-- =====================================================
