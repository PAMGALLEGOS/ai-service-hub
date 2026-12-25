"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { PlusCircle } from "lucide-react";
import Shell from "@/components/Shell";
import TicketTable from "@/components/TicketTable";
import TicketDetail from "@/components/TicketDetail";
import { api } from "@/lib/api";
import { Empty, PageTitle, Spinner } from "@/components/ui";

function MyTickets() {
  const params = useSearchParams();
  const router = useRouter();
  const [tickets, setTickets] = useState(null);
  const code = params.get("code");
  useEffect(() => { api("/tickets").then(setTickets).catch(() => setTickets([])); }, [code]);
  return (
    <>
      <PageTitle title="Mis tickets" subtitle="Solo ves tus propias solicitudes, con su estado y su trazabilidad completa.">
        <Link href="/request" className="btn btn-primary"><PlusCircle size={16} />Nueva solicitud</Link>
      </PageTitle>
      {!tickets && <Spinner />}
      {tickets?.length === 0 && <Empty>No tienes solicitudes todavía.</Empty>}
      {tickets?.length > 0 && <TicketTable tickets={tickets} onOpen={(c) => router.push(`/my-tickets?code=${c}`)} />}
      {code && <TicketDetail code={code} onClose={() => router.push("/my-tickets")} />}
    </>
  );
}

export default function Page() {
  return <Shell><Suspense><MyTickets /></Suspense></Shell>;
}
