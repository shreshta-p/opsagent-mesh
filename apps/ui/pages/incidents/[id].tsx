import { useState, useEffect } from 'react'
import { useRouter } from 'next/router'
import Link from 'next/link'
import axios from 'axios'

interface Finding {
  id: string
  type: string
  payload: any
  score?: number
  created_at: string
}

interface Incident {
  id: string
  created_at: string
  updated_at: string
  status: string
  severity: string
  service: string
  fingerprint?: string
  summary_json?: any
  symptom?: string
  findings: Finding[]
}

export default function IncidentDetail() {
  const router = useRouter()
  const { id } = router.query
  const [incident, setIncident] = useState<Incident | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

  useEffect(() => {
    if (id) {
      fetchIncident(id as string)
    }
  }, [id])

  const fetchIncident = async (incidentId: string) => {
    try {
      const response = await axios.get(`${API_URL}/incidents/${incidentId}`)
      setIncident(response.data)
    } catch (err) {
      // For MVP, show mock data
      setIncident({
        id: incidentId,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        status: 'communicated',
        severity: 'high',
        service: 'checkout',
        symptom: 'p95 latency > 2s after deployment',
        fingerprint: 'checkout-latency-spike',
        findings: [
          {
            id: '1',
            type: 'sentinel',
            payload: { dedup: false, blast_radius: ['checkout'] },
            created_at: new Date().toISOString()
          },
          {
            id: '2', 
            type: 'topology',
            payload: { impacted: ['checkout', 'payments', 'inventory'], primary_service: 'checkout' },
            created_at: new Date().toISOString()
          },
          {
            id: '3',
            type: 'hypothesis',
            payload: {
              hypotheses: [
                { cause: 'N+1 database query after recent deployment', evidence: 'Multiple connection timeouts in logs', confidence: 0.85 },
                { cause: 'Database connection pool exhaustion', evidence: 'Pool at maximum capacity errors', confidence: 0.70 }
              ]
            },
            score: 0.85,
            created_at: new Date().toISOString()
          },
          {
            id: '4',
            type: 'comms',
            payload: { slack_ts: 'sent_12345678', platform: 'slack' },
            created_at: new Date().toISOString()
          }
        ]
      })
    } finally {
      setLoading(false)
    }
  }

  const renderFinding = (finding: Finding) => {
    switch (finding.type) {
      case 'sentinel':
        return (
          <div className="p-4 bg-blue-50 border border-blue-200 rounded">
            <h4 className="font-medium text-blue-900 mb-2">🛡️ Sentinel Analysis</h4>
            <div className="text-sm text-blue-700">
              <p>Duplicate: {finding.payload.dedup ? 'Yes' : 'No'}</p>
              <p>Blast Radius: {finding.payload.blast_radius?.join(', ')}</p>
            </div>
          </div>
        )

      case 'topology':
        return (
          <div className="p-4 bg-purple-50 border border-purple-200 rounded">
            <h4 className="font-medium text-purple-900 mb-2">🗺️ Topology Analysis</h4>
            <div className="text-sm text-purple-700">
              <p>Primary Service: {finding.payload.primary_service}</p>
              <p>Impacted Services: {finding.payload.impacted?.join(', ')}</p>
            </div>
          </div>
        )

      case 'hypothesis':
        return (
          <div className="p-4 bg-yellow-50 border border-yellow-200 rounded">
            <h4 className="font-medium text-yellow-900 mb-2">🧠 Root Cause Hypotheses</h4>
            <div className="space-y-3">
              {finding.payload.hypotheses?.map((hyp: any, idx: number) => (
                <div key={idx} className="text-sm">
                  <div className="font-medium text-yellow-800">
                    {hyp.cause} ({Math.round(hyp.confidence * 100)}% confidence)
                  </div>
                  <div className="text-yellow-600 mt-1">{hyp.evidence}</div>
                </div>
              ))}
            </div>
          </div>
        )

      case 'comms':
        return (
          <div className="p-4 bg-green-50 border border-green-200 rounded">
            <h4 className="font-medium text-green-900 mb-2">📢 Communications</h4>
            <div className="text-sm text-green-700">
              <p>Platform: {finding.payload.platform}</p>
              <p>Status: {finding.payload.summary_sent ? 'Sent' : 'Pending'}</p>
            </div>
          </div>
        )

      default:
        return (
          <div className="p-4 bg-gray-50 border border-gray-200 rounded">
            <h4 className="font-medium text-gray-900 mb-2">{finding.type}</h4>
            <pre className="text-xs text-gray-600 overflow-x-auto">
              {JSON.stringify(finding.payload, null, 2)}
            </pre>
          </div>
        )
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-4xl mx-auto">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-300 rounded w-64 mb-8"></div>
            <div className="space-y-4">
              {[...Array(4)].map((_, i) => (
                <div key={i} className="h-32 bg-gray-300 rounded"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    )
  }

  if (error || !incident) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-4xl mx-auto">
          <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
            Error loading incident: {error || 'Incident not found'}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto">
        <div className="mb-6">
          <Link href="/" className="text-blue-600 hover:text-blue-800 text-sm">
            ← Back to Incidents
          </Link>
        </div>

        <div className="bg-white shadow rounded-lg overflow-hidden mb-6">
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <h1 className="text-2xl font-bold text-gray-900">
                Incident {incident.id.slice(0, 8)}
              </h1>
              <span className={`px-3 py-1 text-sm font-medium rounded-full ${
                incident.severity === 'critical' ? 'text-red-600 bg-red-100' :
                incident.severity === 'high' ? 'text-orange-600 bg-orange-100' :
                incident.severity === 'medium' ? 'text-yellow-600 bg-yellow-100' :
                'text-green-600 bg-green-100'
              }`}>
                {incident.severity.toUpperCase()}
              </span>
            </div>
          </div>

          <div className="px-6 py-4 grid grid-cols-2 gap-4">
            <div>
              <dt className="text-sm font-medium text-gray-500">Service</dt>
              <dd className="text-lg font-medium text-gray-900">{incident.service}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Status</dt>
              <dd className="text-lg font-medium text-gray-900">{incident.status}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Created</dt>
              <dd className="text-sm text-gray-900">{new Date(incident.created_at).toLocaleString()}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Updated</dt>
              <dd className="text-sm text-gray-900">{new Date(incident.updated_at).toLocaleString()}</dd>
            </div>
            {incident.symptom && (
              <div className="col-span-2">
                <dt className="text-sm font-medium text-gray-500">Symptom</dt>
                <dd className="text-sm text-gray-900">{incident.symptom}</dd>
              </div>
            )}
          </div>
        </div>

        <div className="space-y-6">
          <h2 className="text-xl font-semibold text-gray-900">Analysis Timeline</h2>
          
          {incident.findings
            .sort((a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime())
            .map((finding) => (
              <div key={finding.id} className="relative">
                <div className="flex items-start space-x-4">
                  <div className="flex-shrink-0">
                    <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                      <div className="w-3 h-3 bg-blue-600 rounded-full"></div>
                    </div>
                  </div>
                  <div className="flex-grow">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs text-gray-500">
                        {new Date(finding.created_at).toLocaleString()}
                      </span>
                      {finding.score && (
                        <span className="text-xs text-gray-500">
                          Score: {Math.round(finding.score * 100)}%
                        </span>
                      )}
                    </div>
                    {renderFinding(finding)}
                  </div>
                </div>
              </div>
            ))}
        </div>
      </div>
    </div>
  )
}