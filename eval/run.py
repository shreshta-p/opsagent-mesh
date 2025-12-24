import os
import sys
import requests
import time
import json
from datetime import datetime
from typing import Dict, Any

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

API_URL = os.getenv("API_URL", "http://localhost:8000")

def create_test_scenarios():
    """Create 3 synthetic incident scenarios"""
    scenarios = [
        {
            "name": "N+1 query after deploy",
            "alert": {
                "id": "alert_001",
                "service": "checkout", 
                "severity": "high",
                "ts": datetime.utcnow().isoformat() + "Z",
                "symptom": "p95 latency > 2s after deployment",
                "fingerprint": "checkout-latency-spike-deploy"
            },
            "expected_causes": ["n+1 query", "database", "deployment"]
        },
        {
            "name": "DB connection pool exhausted", 
            "alert": {
                "id": "alert_002",
                "service": "checkout",
                "severity": "critical", 
                "ts": datetime.utcnow().isoformat() + "Z",
                "symptom": "Connection timeout errors increasing",
                "fingerprint": "checkout-db-pool-exhausted"
            },
            "expected_causes": ["connection pool", "database", "capacity"]
        },
        {
            "name": "Cache miss storm",
            "alert": {
                "id": "alert_003", 
                "service": "checkout",
                "severity": "medium",
                "ts": datetime.utcnow().isoformat() + "Z", 
                "symptom": "High database load with cache errors",
                "fingerprint": "checkout-cache-miss-storm"
            },
            "expected_causes": ["cache", "redis", "miss"]
        }
    ]
    return scenarios

def post_alert(alert: Dict[str, Any]) -> str:
    """Post alert and return incident ID"""
    response = requests.post(
        f"{API_URL}/ingest/alert",
        json=alert,
        timeout=30
    )
    response.raise_for_status()
    return response.json()["incident_id"]

def wait_for_analysis(incident_id: str, max_wait: int = 60) -> Dict[str, Any]:
    """Wait for incident analysis to complete"""
    for i in range(max_wait):
        response = requests.get(f"{API_URL}/incidents/{incident_id}")
        response.raise_for_status()
        incident = response.json()
        
        # Check if analysis is complete
        findings = incident.get("findings", [])
        has_hypothesis = any(f["type"] == "hypothesis" for f in findings)
        has_comms = any(f["type"] == "comms" for f in findings)
        
        if has_hypothesis and has_comms:
            return incident
        
        time.sleep(1)
    
    raise TimeoutError(f"Analysis did not complete within {max_wait} seconds")

def evaluate_scenario(scenario: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate a single scenario"""
    print(f"\n🧪 Testing: {scenario['name']}")
    
    start_time = time.time()
    
    # Post alert
    incident_id = post_alert(scenario["alert"])
    print(f"   Created incident: {incident_id[:8]}")
    
    # Wait for analysis
    try:
        incident = wait_for_analysis(incident_id)
        analysis_time = time.time() - start_time
        
        # Extract findings
        findings = incident.get("findings", [])
        hypothesis_finding = next((f for f in findings if f["type"] == "hypothesis"), None)
        
        if hypothesis_finding:
            hypotheses = hypothesis_finding["payload"].get("hypotheses", [])
            hypothesis_count = len(hypotheses)
            top_confidence = max((h.get("confidence", 0) for h in hypotheses), default=0)
            
            # Check if any expected causes are mentioned
            hypothesis_text = " ".join([h.get("cause", "").lower() + " " + h.get("evidence", "").lower() 
                                      for h in hypotheses])
            
            matches = sum(1 for cause in scenario["expected_causes"] 
                         if cause.lower() in hypothesis_text)
            relevance_score = matches / len(scenario["expected_causes"])
        else:
            hypothesis_count = 0
            top_confidence = 0
            relevance_score = 0
        
        print(f"   ✅ Analysis completed in {analysis_time:.1f}s")
        print(f"   📊 Hypotheses: {hypothesis_count}, Top confidence: {top_confidence:.0%}")
        print(f"   🎯 Relevance: {relevance_score:.0%}")
        
        return {
            "scenario": scenario["name"],
            "incident_id": incident_id,
            "success": True,
            "time_to_first_hypothesis": analysis_time,
            "hypothesis_count": hypothesis_count,
            "top_confidence": top_confidence,
            "relevance_score": relevance_score,
            "hypotheses": hypotheses if hypothesis_finding else []
        }
        
    except Exception as e:
        print(f"   ❌ Failed: {str(e)}")
        return {
            "scenario": scenario["name"],
            "incident_id": incident_id,
            "success": False,
            "error": str(e),
            "time_to_first_hypothesis": None,
            "hypothesis_count": 0,
            "top_confidence": 0,
            "relevance_score": 0
        }

def main():
    """Run evaluation harness"""
    print("🔬 OpsAgent Mesh Evaluation Harness")
    print("="*50)
    
    # Check API health
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        response.raise_for_status()
        print("✅ API is healthy")
    except Exception as e:
        print(f"❌ API health check failed: {e}")
        return 1
    
    scenarios = create_test_scenarios()
    results = []
    
    for scenario in scenarios:
        result = evaluate_scenario(scenario)
        results.append(result)
        time.sleep(2)  # Brief pause between scenarios
    
    # Print summary table
    print("\n📈 Evaluation Results")
    print("="*80)
    print(f"{'Scenario':<30} {'Success':<8} {'Time(s)':<8} {'Hyp#':<5} {'Conf':<6} {'Rel':<5}")
    print("-"*80)
    
    successful = 0
    total_time = 0
    total_hypotheses = 0
    total_confidence = 0
    
    for result in results:
        success_icon = "✅" if result["success"] else "❌"
        time_str = f"{result['time_to_first_hypothesis']:.1f}" if result.get('time_to_first_hypothesis') else "N/A"
        conf_str = f"{result['top_confidence']:.0%}" if result['top_confidence'] else "0%"
        rel_str = f"{result['relevance_score']:.0%}" if result['relevance_score'] else "0%"
        
        print(f"{result['scenario']:<30} {success_icon:<8} {time_str:<8} {result['hypothesis_count']:<5} {conf_str:<6} {rel_str:<5}")
        
        if result["success"]:
            successful += 1
            if result.get('time_to_first_hypothesis'):
                total_time += result['time_to_first_hypothesis']
            total_hypotheses += result['hypothesis_count']
            total_confidence += result['top_confidence']
    
    print("-"*80)
    if successful > 0:
        avg_time = total_time / successful
        avg_hypotheses = total_hypotheses / successful
        avg_confidence = total_confidence / successful
        
        print(f"📊 Summary: {successful}/{len(scenarios)} successful")
        print(f"   Average time to hypothesis: {avg_time:.1f}s")
        print(f"   Average hypotheses per incident: {avg_hypotheses:.1f}")
        print(f"   Average confidence: {avg_confidence:.0%}")
    else:
        print("❌ No successful evaluations")
    
    return 0 if successful == len(scenarios) else 1

if __name__ == "__main__":
    sys.exit(main())