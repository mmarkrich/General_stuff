export function MessagingTab() {
  return (
    <div className="card p-8 text-center">
      <div className="mb-2 text-3xl">✉️</div>
      <h3 className="text-lg font-bold text-slate-800">Messaging</h3>
      <p className="mx-auto mt-2 max-w-xl text-sm text-slate-500">
        Threaded, in-platform messaging is part of the broader build (Phase 1, Weeks 9–10) and is
        not included in this sealed-bid vertical slice. The data model and access rules are already
        defined:
      </p>
      <ul className="mx-auto mt-3 max-w-md space-y-1 text-left text-sm text-slate-500">
        <li>• Proposers may message only the buyer team — never other proposers.</li>
        <li>• Proposers never see other proposers as recipients.</li>
        <li>• The Independent Observer can see all threads for compliance monitoring.</li>
      </ul>
    </div>
  );
}
