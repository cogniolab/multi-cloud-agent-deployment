#!/usr/bin/env python3
"""
Multi-Cloud Cost Calculator for AI Agent Deployment

Calculate and compare costs across AWS, GCP, and Azure for deploying AI agents.

Usage:
    python calculator.py                    # Interactive mode
    python calculator.py --scenario itsm    # Use predefined scenario
    python calculator.py --help             # Show help
"""

import json
import argparse
from dataclasses import dataclass
from typing import Dict, List, Tuple
from pathlib import Path


@dataclass
class UsageProfile:
    """User's usage profile for cost estimation."""
    requests_per_month: int
    avg_input_tokens: int
    avg_output_tokens: int
    avg_duration_seconds: float
    storage_gb: float
    data_transfer_gb: float = 10.0  # Default 10GB/month


@dataclass
class CostBreakdown:
    """Cost breakdown for a cloud provider."""
    provider: str
    llm_cost: float
    compute_cost: float
    storage_cost: float
    networking_cost: float
    total_cost: float

    def print_breakdown(self):
        """Print detailed cost breakdown."""
        print(f"\n{'='*60}")
        print(f"{self.provider.upper()} COST BREAKDOWN")
        print(f"{'='*60}")
        print(f"LLM API:            ${self.llm_cost:>10.2f}")
        print(f"Compute:            ${self.compute_cost:>10.2f}")
        print(f"Storage:            ${self.storage_cost:>10.2f}")
        print(f"Networking:         ${self.networking_cost:>10.2f}")
        print(f"{'-'*60}")
        print(f"TOTAL:              ${self.total_cost:>10.2f}/month")
        print(f"{'='*60}")


class CostCalculator:
    """Calculate costs for deploying AI agents on different clouds."""

    def __init__(self, pricing_file: str = "cost_models.json"):
        """Initialize calculator with pricing data."""
        pricing_path = Path(__file__).parent / pricing_file
        with open(pricing_path, 'r') as f:
            data = json.load(f)
            self.pricing = data['pricing']
            self.scenarios = data['scenarios']

    def calculate_aws_cost(self, profile: UsageProfile, model: str = "bedrock_claude_sonnet") -> CostBreakdown:
        """Calculate AWS deployment costs."""
        aws = self.pricing['aws']

        # LLM costs (Bedrock)
        llm_pricing = aws['llm'][model]
        total_input_tokens = profile.requests_per_month * profile.avg_input_tokens
        total_output_tokens = profile.requests_per_month * profile.avg_output_tokens

        llm_cost = (
            (total_input_tokens / 1_000_000) * llm_pricing['input_per_1m_tokens'] +
            (total_output_tokens / 1_000_000) * llm_pricing['output_per_1m_tokens']
        )

        # Compute costs (Lambda)
        lambda_pricing = aws['compute']['lambda']
        requests_billable = max(0, profile.requests_per_month - lambda_pricing['free_tier_requests'])
        compute_cost = (requests_billable / 1_000_000) * lambda_pricing['per_1m_requests']

        # GB-seconds (assume 512MB = 0.5GB per invocation)
        gb_seconds = profile.requests_per_month * profile.avg_duration_seconds * 0.5
        gb_seconds_billable = max(0, gb_seconds - lambda_pricing['free_tier_gb_seconds'])
        compute_cost += gb_seconds_billable * lambda_pricing['per_gb_second']

        # Storage costs (DynamoDB)
        dynamo_pricing = aws['storage']['dynamodb']
        # Estimate 10 writes + 100 reads per request
        writes = (profile.requests_per_month * 10) / 1_000_000
        reads = (profile.requests_per_month * 100) / 1_000_000

        storage_cost = (
            writes * dynamo_pricing['write_per_1m_units'] +
            reads * dynamo_pricing['read_per_1m_units'] +
            profile.storage_gb * dynamo_pricing['storage_per_gb_month']
        )

        # Networking costs (API Gateway + data transfer)
        api_gw_pricing = aws['networking']['api_gateway']
        networking_cost = (
            (profile.requests_per_month / 1_000_000) * api_gw_pricing['per_1m_requests'] +
            profile.data_transfer_gb * aws['networking']['data_transfer_out_per_gb']
        )

        total = llm_cost + compute_cost + storage_cost + networking_cost

        return CostBreakdown("AWS", llm_cost, compute_cost, storage_cost, networking_cost, total)

    def calculate_gcp_cost(self, profile: UsageProfile, model: str = "vertex_claude_sonnet") -> CostBreakdown:
        """Calculate GCP deployment costs."""
        gcp = self.pricing['gcp']

        # LLM costs (Vertex AI)
        llm_pricing = gcp['llm'][model]
        total_input_tokens = profile.requests_per_month * profile.avg_input_tokens
        total_output_tokens = profile.requests_per_month * profile.avg_output_tokens

        llm_cost = (
            (total_input_tokens / 1_000_000) * llm_pricing['input_per_1m_tokens'] +
            (total_output_tokens / 1_000_000) * llm_pricing['output_per_1m_tokens']
        )

        # Compute costs (Cloud Run)
        cloud_run_pricing = gcp['compute']['cloud_run']
        requests_billable = max(0, profile.requests_per_month - cloud_run_pricing['free_tier_requests'])
        compute_cost = (requests_billable / 1_000_000) * cloud_run_pricing['per_1m_requests']

        # CPU and memory (assume 1 vCPU, 2GB RAM per request)
        cpu_time = profile.requests_per_month * profile.avg_duration_seconds
        memory_gb_seconds = profile.requests_per_month * profile.avg_duration_seconds * 2.0

        compute_cost += (
            cpu_time * cloud_run_pricing['cpu_per_second'] +
            memory_gb_seconds * cloud_run_pricing['memory_per_gb_second']
        )

        # Storage costs (Firestore)
        firestore_pricing = gcp['storage']['firestore']
        # Estimate 10 writes + 100 reads per request
        writes = (profile.requests_per_month * 10) / 100_000
        reads = (profile.requests_per_month * 100) / 100_000

        storage_cost = (
            writes * firestore_pricing['write_per_100k'] +
            reads * firestore_pricing['read_per_100k'] +
            profile.storage_gb * firestore_pricing['storage_per_gb_month']
        )

        # Networking costs (Load Balancer + data transfer)
        lb_pricing = gcp['networking']['load_balancer']
        networking_cost = (
            (profile.requests_per_month / 1_000_000) * lb_pricing['per_1m_requests'] +
            profile.data_transfer_gb * gcp['networking']['data_transfer_out_per_gb']
        )

        total = llm_cost + compute_cost + storage_cost + networking_cost

        return CostBreakdown("GCP", llm_cost, compute_cost, storage_cost, networking_cost, total)

    def calculate_azure_cost(self, profile: UsageProfile, model: str = "openai_gpt4_turbo") -> CostBreakdown:
        """Calculate Azure deployment costs."""
        azure = self.pricing['azure']

        # LLM costs (Azure OpenAI)
        llm_pricing = azure['llm'][model]
        total_input_tokens = profile.requests_per_month * profile.avg_input_tokens
        total_output_tokens = profile.requests_per_month * profile.avg_output_tokens

        llm_cost = (
            (total_input_tokens / 1_000_000) * llm_pricing['input_per_1m_tokens'] +
            (total_output_tokens / 1_000_000) * llm_pricing['output_per_1m_tokens']
        )

        # Compute costs (Azure Functions)
        functions_pricing = azure['compute']['functions']
        executions_billable = max(0, profile.requests_per_month - functions_pricing['free_tier_executions'])
        compute_cost = (executions_billable / 1_000_000) * functions_pricing['per_1m_executions']

        # GB-seconds (assume 512MB = 0.5GB per execution)
        gb_seconds = profile.requests_per_month * profile.avg_duration_seconds * 0.5
        gb_seconds_billable = max(0, gb_seconds - functions_pricing['free_tier_gb_seconds'])
        compute_cost += gb_seconds_billable * functions_pricing['per_gb_second']

        # Storage costs (Cosmos DB)
        cosmos_pricing = azure['storage']['cosmos_db']
        # Estimate 100 RU/s for this workload, running 730 hours/month
        ru_hours = 100 * 730
        storage_cost = (
            (ru_hours / 100) * cosmos_pricing['per_100_ru_hour'] +
            profile.storage_gb * cosmos_pricing['storage_per_gb_month']
        )

        # Networking costs (API Management + data transfer)
        api_mgmt_pricing = azure['networking']['api_management']
        networking_cost = (
            (profile.requests_per_month / 1_000_000) * api_mgmt_pricing['per_1m_requests'] +
            profile.data_transfer_gb * azure['networking']['data_transfer_out_per_gb']
        )

        total = llm_cost + compute_cost + storage_cost + networking_cost

        return CostBreakdown("Azure", llm_cost, compute_cost, storage_cost, networking_cost, total)

    def compare_all(self, profile: UsageProfile) -> List[CostBreakdown]:
        """Compare costs across all cloud providers."""
        aws_cost = self.calculate_aws_cost(profile)
        gcp_cost = self.calculate_gcp_cost(profile)
        azure_cost = self.calculate_azure_cost(profile)

        return sorted([aws_cost, gcp_cost, azure_cost], key=lambda x: x.total_cost)

    def print_comparison(self, results: List[CostBreakdown]):
        """Print comparison table."""
        print("\n" + "="*80)
        print(" " * 25 + "COST COMPARISON")
        print("="*80)
        print(f"{'Provider':<15} {'LLM':<12} {'Compute':<12} {'Storage':<12} {'Network':<12} {'TOTAL':<12}")
        print("-"*80)

        for result in results:
            print(f"{result.provider:<15} "
                  f"${result.llm_cost:<11.2f} "
                  f"${result.compute_cost:<11.2f} "
                  f"${result.storage_cost:<11.2f} "
                  f"${result.networking_cost:<11.2f} "
                  f"${result.total_cost:<11.2f}")

        print("="*80)

        # Show savings
        cheapest = results[0]
        most_expensive = results[-1]
        savings = most_expensive.total_cost - cheapest.total_cost
        savings_pct = (savings / most_expensive.total_cost) * 100

        print(f"\n💰 SAVINGS: Choose {cheapest.provider} over {most_expensive.provider}")
        print(f"   Save ${savings:.2f}/month ({savings_pct:.1f}% reduction)")
        print(f"   Annual savings: ${savings * 12:.2f}")

    def get_recommendation(self, results: List[CostBreakdown], profile: UsageProfile) -> str:
        """Get recommendation based on results."""
        cheapest = results[0]

        recommendation = f"\n{'='*80}\n"
        recommendation += " " * 30 + "RECOMMENDATION\n"
        recommendation += f"{'='*80}\n\n"

        recommendation += f"✅ **{cheapest.provider}** is the most cost-effective option\n\n"

        recommendation += f"Monthly cost: ${cheapest.total_cost:.2f}\n"
        recommendation += f"Annual cost: ${cheapest.total_cost * 12:.2f}\n\n"

        # Add context-specific recommendations
        if profile.requests_per_month < 1000:
            recommendation += "💡 TIP: With low volume, all clouds offer generous free tiers.\n"
            recommendation += "   Choose based on existing infrastructure and team expertise.\n"
        elif profile.requests_per_month > 50000:
            recommendation += "💡 TIP: At this scale, consider reserved capacity and enterprise agreements.\n"
            recommendation += "   Contact cloud sales for volume discounts (20-40% off).\n"

        recommendation += "\n" + "="*80 + "\n"

        return recommendation


def interactive_mode(calculator: CostCalculator):
    """Interactive CLI for cost calculation."""
    print("\n" + "="*80)
    print(" " * 20 + "MULTI-CLOUD COST CALCULATOR")
    print(" " * 25 + "for AI Agent Deployment")
    print("="*80)

    print("\nSelect a scenario or enter custom values:")
    print("1. IT Support Agent (ITSM)")
    print("2. Customer Service Agent")
    print("3. Sales Assistant")
    print("4. Code Generation Agent")
    print("5. Custom")

    choice = input("\nEnter choice (1-5): ").strip()

    if choice in ['1', '2', '3', '4']:
        scenario_map = {
            '1': 'itsm_agent',
            '2': 'customer_service',
            '3': 'sales_assistant',
            '4': 'code_generation'
        }
        scenario = calculator.scenarios[scenario_map[choice]]

        print(f"\nUsing scenario: {scenario['name']}")
        print(f"Description: {scenario['description']}")

        profile = UsageProfile(
            requests_per_month=scenario['default_requests_per_month'],
            avg_input_tokens=scenario['avg_input_tokens'],
            avg_output_tokens=scenario['avg_output_tokens'],
            avg_duration_seconds=scenario['avg_duration_seconds'],
            storage_gb=scenario['storage_gb']
        )

    else:
        print("\nEnter custom values:")
        requests = int(input("Requests per month: "))
        input_tokens = int(input("Average input tokens per request: "))
        output_tokens = int(input("Average output tokens per request: "))
        duration = float(input("Average duration per request (seconds): "))
        storage = float(input("Storage needed (GB): "))

        profile = UsageProfile(
            requests_per_month=requests,
            avg_input_tokens=input_tokens,
            avg_output_tokens=output_tokens,
            avg_duration_seconds=duration,
            storage_gb=storage
        )

    # Calculate costs
    print("\nCalculating costs across AWS, GCP, and Azure...")
    results = calculator.compare_all(profile)

    # Show detailed breakdowns
    for result in results:
        result.print_breakdown()

    # Show comparison
    calculator.print_comparison(results)

    # Show recommendation
    print(calculator.get_recommendation(results, profile))

    # Export option
    export = input("\nExport results to CSV? (y/n): ").strip().lower()
    if export == 'y':
        import csv
        filename = "cost_comparison.csv"
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Provider', 'LLM Cost', 'Compute Cost', 'Storage Cost', 'Networking Cost', 'Total Cost'])
            for result in results:
                writer.writerow([result.provider, result.llm_cost, result.compute_cost,
                               result.storage_cost, result.networking_cost, result.total_cost])
        print(f"✅ Results exported to {filename}")


def main():
    parser = argparse.ArgumentParser(description="Multi-cloud cost calculator for AI agent deployment")
    parser.add_argument('--scenario', choices=['itsm', 'customer', 'sales', 'code'],
                       help="Use predefined scenario")
    parser.add_argument('--requests', type=int, help="Requests per month")
    parser.add_argument('--input-tokens', type=int, help="Average input tokens")
    parser.add_argument('--output-tokens', type=int, help="Average output tokens")
    parser.add_argument('--duration', type=float, help="Average duration (seconds)")
    parser.add_argument('--storage', type=float, help="Storage (GB)")

    args = parser.parse_args()

    calculator = CostCalculator()

    if args.scenario:
        # Use predefined scenario
        scenario_map = {
            'itsm': 'itsm_agent',
            'customer': 'customer_service',
            'sales': 'sales_assistant',
            'code': 'code_generation'
        }
        scenario = calculator.scenarios[scenario_map[args.scenario]]

        profile = UsageProfile(
            requests_per_month=scenario['default_requests_per_month'],
            avg_input_tokens=scenario['avg_input_tokens'],
            avg_output_tokens=scenario['avg_output_tokens'],
            avg_duration_seconds=scenario['avg_duration_seconds'],
            storage_gb=scenario['storage_gb']
        )

        results = calculator.compare_all(profile)
        calculator.print_comparison(results)
        print(calculator.get_recommendation(results, profile))

    elif all([args.requests, args.input_tokens, args.output_tokens, args.duration, args.storage]):
        # Use command-line args
        profile = UsageProfile(
            requests_per_month=args.requests,
            avg_input_tokens=args.input_tokens,
            avg_output_tokens=args.output_tokens,
            avg_duration_seconds=args.duration,
            storage_gb=args.storage
        )

        results = calculator.compare_all(profile)
        calculator.print_comparison(results)
        print(calculator.get_recommendation(results, profile))

    else:
        # Interactive mode
        interactive_mode(calculator)


if __name__ == "__main__":
    main()
