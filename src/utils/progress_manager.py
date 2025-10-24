"""
Progress Manager with Rich Progress Bars
Provides visual feedback for pipeline execution
"""

from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import logging

from rich.console import Console
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
    TimeRemainingColumn,
    TimeElapsedColumn
)
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich import box

logger = logging.getLogger(__name__)


class PipelineProgressManager:
    """
    Manages progress tracking with rich progress bars.
    Provides phase-level and overall pipeline progress.
    """
    
    def __init__(self, total_phases: int = 10, non_interactive: bool = False):
        """
        Initialize progress manager.
        
        Args:
            total_phases: Total number of phases in pipeline
            non_interactive: If True, use simple logging instead of progress bars
        """
        self.total_phases = total_phases
        self.non_interactive = non_interactive
        self.console = Console()
        
        # Phase tracking
        self.current_phase_num = 0
        self.current_phase_name = ""
        self.phase_start_time = None
        
        # Overall progress
        self.pipeline_start_time = datetime.now()
        self.completed_phases = 0
        self.skipped_phases = 0
        self.failed_phases = 0
        
        # Progress bars
        self.overall_progress = None
        self.phase_progress = None
        self.overall_task_id = None
        self.phase_task_id = None
        
        logger.info("Progress manager initialized")
    
    def start_pipeline(self, source_dir: str):
        """
        Start pipeline progress tracking.
        
        Args:
            source_dir: Source directory being processed
        """
        self.pipeline_start_time = datetime.now()
        
        if self.non_interactive:
            logger.info(f"Pipeline started: {source_dir}")
            return
        
        # Create overall progress bar
        self.overall_progress = Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.description}"),
            BarColumn(complete_style="green", finished_style="bold green"),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=self.console
        )
        
        self.overall_task_id = self.overall_progress.add_task(
            f"[bold]Pipeline Progress",
            total=self.total_phases
        )
        
        self.overall_progress.start()
        
        self.console.print(Panel(
            f"[bold cyan]Document Analysis Pipeline[/bold cyan]\n"
            f"Source: {source_dir}\n"
            f"Started: {self.pipeline_start_time.strftime('%Y-%m-%d %H:%M:%S')}",
            box=box.DOUBLE,
            border_style="cyan"
        ))
    
    def start_phase(self, phase_num: int, phase_name: str, total_items: Optional[int] = None):
        """
        Start tracking a phase.
        
        Args:
            phase_num: Phase number (0-9)
            phase_name: Human-readable phase name
            total_items: Optional total items to process in this phase
        """
        self.current_phase_num = phase_num
        self.current_phase_name = phase_name
        self.phase_start_time = datetime.now()
        
        if self.non_interactive:
            logger.info(f"Phase {phase_num:02d} started: {phase_name}")
            return
        
        # Create phase-specific progress bar
        self.phase_progress = Progress(
            SpinnerColumn(),
            TextColumn("[bold cyan]{task.description}"),
            BarColumn(complete_style="cyan", finished_style="bold cyan"),
            TaskProgressColumn(),
            TimeRemainingColumn(),
            console=self.console
        )
        
        description = f"Phase {phase_num:02d}: {phase_name}"
        
        if total_items:
            self.phase_task_id = self.phase_progress.add_task(
                description,
                total=total_items
            )
        else:
            # Indeterminate progress
            self.phase_task_id = self.phase_progress.add_task(
                description,
                total=None
            )
        
        self.phase_progress.start()
    
    def update_phase(self, advance: int = 1, message: Optional[str] = None):
        """
        Update phase progress.
        
        Args:
            advance: Number of items completed
            message: Optional status message
        """
        if self.non_interactive:
            if message:
                logger.info(message)
            return
        
        if self.phase_progress and self.phase_task_id is not None:
            self.phase_progress.update(
                self.phase_task_id,
                advance=advance,
                description=f"Phase {self.current_phase_num:02d}: {self.current_phase_name}" + 
                           (f" - {message}" if message else "")
            )
    
    def complete_phase(self, success: bool = True, message: Optional[str] = None):
        """
        Mark phase as complete.
        
        Args:
            success: Whether phase completed successfully
            message: Optional completion message
        """
        if self.phase_progress:
            self.phase_progress.stop()
            self.phase_progress = None
            self.phase_task_id = None
        
        # Update overall progress
        if success:
            self.completed_phases += 1
            if self.overall_progress and self.overall_task_id is not None:
                self.overall_progress.update(self.overall_task_id, advance=1)
            
            elapsed = datetime.now() - self.phase_start_time if self.phase_start_time else timedelta(0)
            
            if not self.non_interactive:
                self.console.print(
                    f"[green]✓[/green] Phase {self.current_phase_num:02d} complete "
                    f"({elapsed.total_seconds():.1f}s)",
                    style="bold green"
                )
        else:
            self.failed_phases += 1
            if not self.non_interactive:
                self.console.print(
                    f"[red]✗[/red] Phase {self.current_phase_num:02d} failed",
                    style="bold red"
                )
        
        if message and not self.non_interactive:
            self.console.print(f"  {message}")
    
    def skip_phase(self, phase_num: int, phase_name: str, reason: str = "user declined"):
        """
        Mark phase as skipped.
        
        Args:
            phase_num: Phase number
            phase_name: Phase name
            reason: Reason for skipping
        """
        self.skipped_phases += 1
        
        if self.overall_progress and self.overall_task_id is not None:
            self.overall_progress.update(self.overall_task_id, advance=1)
        
        if not self.non_interactive:
            self.console.print(
                f"[yellow]⊘[/yellow] Phase {phase_num:02d}: {phase_name} - {reason}",
                style="yellow"
            )
    
    def complete_pipeline(self, success: bool = True):
        """
        Complete pipeline tracking.
        
        Args:
            success: Whether pipeline completed successfully
        """
        if self.overall_progress:
            self.overall_progress.stop()
            self.overall_progress = None
        
        elapsed = datetime.now() - self.pipeline_start_time
        
        if self.non_interactive:
            logger.info(
                f"Pipeline complete: {self.completed_phases} completed, "
                f"{self.skipped_phases} skipped, {self.failed_phases} failed"
            )
            return
        
        # Create summary table
        table = Table(box=box.SIMPLE, show_header=False)
        table.add_column("Metric", style="bold")
        table.add_column("Value")
        
        table.add_row("Duration", str(elapsed).split('.')[0])
        table.add_row("Completed", f"[green]{self.completed_phases}[/green]")
        table.add_row("Skipped", f"[yellow]{self.skipped_phases}[/yellow]")
        table.add_row("Failed", f"[red]{self.failed_phases}[/red]")
        
        status_emoji = "🎉" if success else "❌"
        status_text = "SUCCESS" if success else "FAILED"
        status_color = "green" if success else "red"
        
        self.console.print()
        self.console.print(Panel(
            table,
            title=f"[bold {status_color}]{status_emoji} Pipeline {status_text} {status_emoji}[/bold {status_color}]",
            box=box.DOUBLE,
            border_style=status_color
        ))
    
    def display_phase_summary(self, phase_name: str, stats: Dict[str, Any]):
        """
        Display phase-specific statistics.
        
        Args:
            phase_name: Phase name
            stats: Dictionary of statistics to display
        """
        if self.non_interactive or not stats:
            return
        
        table = Table(title=f"[bold]{phase_name} Summary[/bold]", box=box.SIMPLE)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="white", justify="right")
        
        for key, value in stats.items():
            # Format key
            key_formatted = key.replace('_', ' ').title()
            
            # Format value
            if isinstance(value, (int, float)):
                if isinstance(value, float):
                    value_formatted = f"{value:,.2f}"
                else:
                    value_formatted = f"{value:,}"
            else:
                value_formatted = str(value)
            
            table.add_row(key_formatted, value_formatted)
        
        self.console.print(table)
        self.console.print()
    
    def print_message(self, message: str, style: str = ""):
        """
        Print a message to console.
        
        Args:
            message: Message to print
            style: Rich style string
        """
        if not self.non_interactive:
            self.console.print(message, style=style)
        else:
            logger.info(message)


# Singleton instance
_progress_manager = None


def get_progress_manager(total_phases: int = 10, non_interactive: bool = False) -> PipelineProgressManager:
    """
    Get or create progress manager singleton.
    
    Args:
        total_phases: Total number of phases
        non_interactive: Non-interactive mode flag
        
    Returns:
        PipelineProgressManager instance
    """
    global _progress_manager
    
    if _progress_manager is None:
        _progress_manager = PipelineProgressManager(total_phases, non_interactive)
    
    return _progress_manager


def reset_progress_manager():
    """Reset progress manager singleton"""
    global _progress_manager
    _progress_manager = None

