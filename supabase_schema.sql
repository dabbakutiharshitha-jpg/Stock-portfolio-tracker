-- ====================================================================
-- SUPABASE POSTGRESQL SCHEMA WITH ROW LEVEL SECURITY (RLS)
-- Stock Portfolio Performance Tracker
-- ====================================================================

-- 1. Enable UUID Extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 2. User Profiles Table (Synced with auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID REFERENCES auth.users(id) ON DELETE CASCADE PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable RLS for profiles
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view their own profile"
    ON public.profiles FOR SELECT
    USING (auth.uid() = id);

CREATE POLICY "Users can update their own profile"
    ON public.profiles FOR UPDATE
    USING (auth.uid() = id);

-- 3. Portfolios Table
CREATE TABLE IF NOT EXISTS public.portfolios (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE NOT NULL,
    name TEXT DEFAULT 'Main Portfolio',
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE public.portfolios ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can manage their own portfolios"
    ON public.portfolios FOR ALL
    USING (auth.uid() = user_id);

-- 4. Holdings Table
CREATE TABLE IF NOT EXISTS public.holdings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE NOT NULL,
    ticker TEXT NOT NULL,
    market TEXT NOT NULL,
    currency TEXT NOT NULL,
    purchase_price NUMERIC(14, 4) NOT NULL CHECK (purchase_price > 0),
    quantity NUMERIC(14, 4) NOT NULL CHECK (quantity > 0),
    date_added DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, ticker)
);

ALTER TABLE public.holdings ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can manage their own holdings"
    ON public.holdings FOR ALL
    USING (auth.uid() = user_id);

-- 5. Transactions Table (Buy and Sell with Realized P&L)
CREATE TABLE IF NOT EXISTS public.transactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE NOT NULL,
    ticker TEXT NOT NULL,
    market TEXT NOT NULL,
    currency TEXT NOT NULL,
    transaction_type TEXT NOT NULL CHECK (transaction_type IN ('BUY', 'SELL')),
    price NUMERIC(14, 4) NOT NULL CHECK (price > 0),
    quantity NUMERIC(14, 4) NOT NULL CHECK (quantity > 0),
    total_amount NUMERIC(14, 4) NOT NULL,
    realized_pnl NUMERIC(14, 4) DEFAULT 0.0,
    transaction_date TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE public.transactions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can manage their own transactions"
    ON public.transactions FOR ALL
    USING (auth.uid() = user_id);

-- 6. Historical Performance Snapshots Table
CREATE TABLE IF NOT EXISTS public.performance_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE NOT NULL,
    snapshot_timestamp TIMESTAMPTZ DEFAULT NOW(),
    ticker TEXT NOT NULL,
    market TEXT NOT NULL,
    currency TEXT NOT NULL,
    purchase_price NUMERIC(14, 4) NOT NULL,
    current_price NUMERIC(14, 4) NOT NULL,
    quantity NUMERIC(14, 4) NOT NULL,
    total_investment NUMERIC(14, 4) NOT NULL,
    current_market_value NUMERIC(14, 4) NOT NULL,
    profit_loss NUMERIC(14, 4) NOT NULL,
    percentage_return NUMERIC(10, 4) NOT NULL
);

ALTER TABLE public.performance_snapshots ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view and manage their own performance snapshots"
    ON public.performance_snapshots FOR ALL
    USING (auth.uid() = user_id);

-- 7. Trigger to automatically create profile on sign up
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, email, full_name)
    VALUES (new.id, new.email, new.raw_user_meta_data->>'full_name');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE OR REPLACE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
