# pylint: disable=line-too-long
"""
Usage:
  treon
  treon [PATH]... [--threads=<number>] [-v] [--exclude=<string>]...

Arguments:
  PATH                File or directory path to find notebooks to test. Searches recursively for directory paths. [default: current working directory]

Options:
  --threads=<number>  Number of parallel threads. Each thread processes one notebook file at a time. [default: 10]
  -e=<string> --exclude=<string>  Option for excluding files or entire directories from testing. All files whose
                      absolute path starts with the specified string are excluded from testing. This option can be
                      specified more than once to exclude multiple files or directories. If the exclude path is
                      a valid directory name, only this directory is excluded.
  -v --verbose        Print detailed output for debugging.
  -h --help           Show this screen.
  --version           Show version.

"""

__version__ = "0.1.3"


import sys
import os
import glob
import logging
import textwrap
from multiprocessing.dummy import Pool as ThreadPool
from docopt import docopt, DocoptExit

from .task import Task

DEFAULT_THREAD_COUNT = 10

LOG = logging.getLogger('treon')


def main():
    try:
        arguments = docopt(__doc__, version=__version__)
    except DocoptExit:
        sys.exit(__doc__)

    setup_logging(arguments)
    LOG.info('Executing treon version %s', __version__)
    thread_count = arguments['--threads'] or DEFAULT_THREAD_COUNT
    notebooks = get_notebooks_to_test(arguments)
    tasks = [Task(notebook) for notebook in notebooks]
    print_test_collection(notebooks)
    trigger_tasks(tasks, thread_count)
    has_failed = print_test_result(tasks)

    if has_failed:
        sys.exit(-1)


def setup_logging(arguments):
    logging.basicConfig(format='%(message)s')
    LOG.setLevel(loglevel(arguments))


def loglevel(arguments):
    verbose = arguments['--verbose']
    return logging.DEBUG if verbose else logging.INFO


def trigger_tasks(tasks, thread_count):
    pool = ThreadPool(int(thread_count))
    pool.map(Task.run_tests, tasks)


def print_test_result(tasks):
    """TODO: Implement this function"""
    failed_tasks = []
    passed_tasks = []
    
    for task in tasks:
        if hasattr(task, 'failed') and task.failed:
            failed_tasks.append(task)
        else:
            passed_tasks.append(task)
    
    total_tasks = len(tasks)
    failed_count = len(failed_tasks)
    passed_count = len(passed_tasks)
    
    # Print summary
    LOG.info('-----------------------------------------------------------------------')
    LOG.info('Test Results Summary')
    LOG.info('-----------------------------------------------------------------------')
    LOG.info('Total notebooks tested: %d', total_tasks)
    LOG.info('Passed: %d', passed_count)
    LOG.info('Failed: %d', failed_count)
    
    if failed_tasks:
        LOG.info('-----------------------------------------------------------------------')
        LOG.info('Failed notebooks:')
        for task in failed_tasks:
            LOG.info('  - %s', task.notebook if hasattr(task, 'notebook') else str(task))
        LOG.info('-----------------------------------------------------------------------')
    
    return failed_count > 0


def print_test_collection(notebooks):
    message = textwrap.dedent("""
              -----------------------------------------------------------------------
              Collected following Notebooks for testing
              -----------------------------------------------------------------------\n""")
    message += '\n'.join(notebooks) + '\n'
    message += '-----------------------------------------------------------------------\n'
    LOG.debug(message)


def filter_results(results, args):
    for exclude_str in args['--exclude']:
        exclude_abs = os.path.abspath(os.path.expanduser(exclude_str))
        if os.path.isdir(exclude_abs):
            exclude_abs += os.sep
        results = [file for file in results if not os.path.abspath(file).startswith(exclude_abs)]
    return results


def get_notebooks_to_test(args):
    paths = args['PATH'] or [os.getcwd()]
    result = []

    for path in paths:
        current_result = []

        if os.path.isdir(path):
            LOG.info('Recursively scanning %s for notebooks...', path)
            path = os.path.join(path, '')  # adds trailing slash (/) if it's missing
            glob_path = path + '**/*.ipynb'
            current_result = glob.glob(glob_path, recursive=True)
        elif os.path.isfile(path):
            if path.lower().endswith('.ipynb'):
                LOG.debug('Testing notebook %s', path)
                current_result = [path]
            else:
                sys.exit('{path} is not a Notebook'.format(path=path))
        else:
            sys.exit('{path} is not a valid path'.format(path=path))

        if not current_result:
            sys.exit('No notebooks to test in {path}'.format(path=path))

        result.extend(current_result)

    return filter_results(result, args)
