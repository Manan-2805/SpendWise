import { ArrowRight, ChartPie, Layers3, ListFilter, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router'
import { Button } from '@/components/ui/button'

const features = [
  { icon: ListFilter, title: 'Transactions', detail: 'Log income and expenses with notes and tags. Filter your ledger by date, type, or category, and edit or delete entries.' },
  { icon: Layers3, title: 'Categories', detail: 'Start with built-in categories or make your own with a color and icon. Move transactions when your categories change.' },
  { icon: ChartPie, title: 'Monthly reports', detail: 'Compare income, expenses, and balance for a month. See a category breakdown and your latest transactions.' },
  { icon: ShieldCheck, title: 'Account controls', detail: 'Manage your profile, verify your email, or change and reset your password. Switch between light and dark while you work.' },
]

export default function LandingPage() {
  return <div className="landing">
    <section className="landing-hero" aria-labelledby="landing-heading">
      <div className="landing-intro">
        <h1 id="landing-heading">Know where your money went.</h1>
        <p>Keep a personal ledger for income and expenses, then see how the month adds up.</p>
        <div className="inline-actions">
          <Button asChild><Link to="/register">Create an account <ArrowRight aria-hidden="true" /></Link></Button>
          <Button asChild variant="outline"><Link to="/login">Sign in</Link></Button>
        </div>
      </div>
      <figure className="surface landing-ledger">
        <figcaption>Example monthly summary</figcaption>
        <dl>
          <div><dt>Income</dt><dd className="income numbers">+3,200.00</dd></div>
          <div><dt>Expenses</dt><dd className="expense numbers">−2,065.50</dd></div>
          <div className="landing-balance"><dt>Balance</dt><dd className="numbers">1,134.50</dd></div>
        </dl>
      </figure>
    </section>
    <section className="landing-features" aria-label="SpendWise features">
      {features.map(({ icon: Icon, title, detail }) => <article className="surface stack" key={title}>
        <Icon aria-hidden="true" />
        <h2>{title}</h2>
        <p>{detail}</p>
      </article>)}
    </section>
  </div>
}
