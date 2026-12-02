"""Check a wheel installation from outside the source checkout using isolated Python."""
import json
import sys
from importlib.metadata import distribution
from pathlib import Path

import financial_report_rag
from financial_report_rag import embeddings, ui
from financial_report_rag.i18n import CATALOGS, translate

package = Path(financial_report_rag.__file__).resolve()
assert package.is_relative_to(Path(sys.prefix).resolve()), 'Package must load from the environment'
metadata = distribution('financial-report-rag')
direct = json.loads(metadata.read_text('direct_url.json') or '{}')
assert not direct.get('dir_info', {}).get('editable', False), 'Install the wheel before this check'
assert set(CATALOGS) == {'en', 'zh-CN'}
assert translate('app.title') == 'Financial report evidence demo'
assert translate('app.title', 'zh-CN') != translate('app.title')
assert Path(ui.__file__).is_file()
assert embeddings.__name__ == 'financial_report_rag.embeddings'
print('Installed wheel imports, UI module and both locale catalogs verified.')
