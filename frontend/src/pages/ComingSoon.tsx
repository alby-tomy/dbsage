export default function ComingSoon({ title, note }: { title: string; note: string }) {
  return (
    <div className="page-header">
      <h1>{title}</h1>
      <p>{note}</p>
    </div>
  )
}
