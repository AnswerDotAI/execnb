"""Display data and capture cell output without a frontend."""
# Adapted from IPython/core/{display,display_functions,displayhook,displaypub}.py
# and IPython/utils/capture.py, Copyright the IPython Development Team (BSD-3-Clause).
import builtins, json, sys, tokenize, warnings
from base64 import b64encode
from contextlib import contextmanager, ExitStack, redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from secrets import token_hex

from fastcore.xtras import detect_mime

__all__ = ['display', 'DisplayHandle', 'update_display', 'clear_output', 'Pretty', 'HTML', 'Markdown', 'Latex', 'Math',
           'SVG', 'Javascript', 'JSON', 'Image', 'display_pretty', 'display_html', 'display_markdown', 'display_svg', 'display_png',
           'display_jpeg', 'display_webp', 'display_latex', 'display_json', 'display_javascript', 'display_pdf']


class DisplayObject:
    """Wrap literal display data. Loading files and URLs is up to the caller."""
    def __init__(self, data, *, metadata=None):
        self.data,self.metadata = data,metadata or {}

    def __repr__(self): return f'<{type(self).__module__}.{type(self).__name__} object>'

    def _data_and_metadata(self):
        return (self.data, deepcopy(self.metadata)) if self.metadata else self.data


class TextDisplayObject(DisplayObject):
    def __init__(self, data, *, metadata=None):
        if not isinstance(data,str): raise TypeError(f"{type(self).__name__} expects text, not {type(data).__name__}")
        super().__init__(data, metadata=metadata)


class Pretty(TextDisplayObject):
    def _repr_pretty_(self, pp, cycle): return pp.text(self.data)


class HTML(TextDisplayObject):
    _repr_html_ = DisplayObject._data_and_metadata
    def __html__(self): return self.data

class Markdown(TextDisplayObject): _repr_markdown_ = DisplayObject._data_and_metadata
class Latex(TextDisplayObject): _repr_latex_ = DisplayObject._data_and_metadata
class Javascript(TextDisplayObject): _repr_javascript_ = DisplayObject._data_and_metadata


class Math(TextDisplayObject):
    def _repr_latex_(self):
        s = r'$\displaystyle %s$' % self.data.strip('$')
        return (s, deepcopy(self.metadata)) if self.metadata else s


class JSON(DisplayObject):
    def __init__(self, data, *, expanded=False, metadata=None, root='root', **kwargs):
        super().__init__(data, metadata={'expanded':expanded, 'root':root, **(metadata or {}), **kwargs})
        if self.data is not None and not isinstance(self.data,(dict,list)):
            raise TypeError(f"{type(self).__name__} expects JSONable dict or list, not {self.data!r}")

    @property
    def data(self): return self._data

    @data.setter
    def data(self, data):
        if isinstance(data,str):
            warnings.warn("JSON expects JSONable dict or list, not JSON strings")
            data = json.loads(data)
        self._data = data

    def _repr_json_(self): return self.data,self.metadata


class SVG(DisplayObject):
    _repr_svg_ = DisplayObject._data_and_metadata

    @property
    def data(self): return self._data

    @data.setter
    def data(self, svg):
        if svg is not None:
            from xml.dom import minidom
            nodes = minidom.parseString(svg).getElementsByTagName('svg')
            if nodes: svg = nodes[0].toxml()
            elif isinstance(svg,bytes): svg = svg.decode(errors='replace')
        self._data = svg


class Image(DisplayObject):
    """Display encoded image bytes (for example the result of a screenshot)."""
    def __init__(self, data, *, width=None, height=None, metadata=None, alt=None):
        super().__init__(data, metadata=metadata)
        for name,value in dict(width=width, height=height, alt=alt).items():
            setattr(self, name, value if value is not None else self.metadata.get(name) or None)

    def _repr_mimebundle_(self, include=None, exclude=None):
        mime = detect_mime(self.data)
        if not mime or not mime.startswith('image/'): raise ValueError("Expected image bytes")
        md = self.metadata.copy()
        if self.width: md['width'] = self.width
        if self.height: md['height'] = self.height
        if self.alt: md['alt'] = self.alt
        return {mime:b64encode(self.data).decode('ascii')}, {mime:md} if md else {}


def _merge(d1, d2):
    """Like update, but merge nested metadata dictionaries."""
    if not isinstance(d2, dict) or not isinstance(d1, dict): return d2
    for key,value in d2.items(): d1[key] = _merge(d1.get(key), value)
    return d1


def _get_shell(): return getattr(builtins, 'get_ipython', lambda: None)()


class DisplayHandle:
    """Publish or update displays sharing an ID."""
    def __init__(self, display_id=None): self.display_id = token_hex(16) if display_id is None else display_id
    def __repr__(self): return f'<{type(self).__name__} display_id={self.display_id}>'
    def display(self, obj, **kwargs): display(obj, display_id=self.display_id, **kwargs)
    def update(self, obj, **kwargs): update_display(obj, display_id=self.display_id, **kwargs)


def display(*objs, include=None, exclude=None, metadata=None, transient=None, display_id=None, raw=False, clear=False, update=False):
    """Publish objects or raw MIME bundles. Return a handle if a display ID is requested."""
    shell = _get_shell()
    if shell is None: return print(*objs)
    if transient is None: transient = {}
    if display_id:
        handle = DisplayHandle(None if display_id is True else display_id)
        transient['display_id'] = handle.display_id
    if update and 'display_id' not in transient: raise TypeError('display_id required for update_display')
    if not objs and display_id: objs,raw = [{}],True
    if clear: clear_output(wait=True)

    for obj in objs:
        if raw: data,md = obj,metadata or {}
        else:
            data,md = shell.display_formatter.format(obj, include=include, exclude=exclude)
            if not data: continue
            if metadata: _merge(md, metadata)
        shell.display_pub.publish(data, md, transient=transient, update=update)
    if display_id: return handle


def _display_mimetype(mimetype, objs, raw=False, metadata=None):
    if metadata: metadata = {mimetype:metadata}
    if raw: objs = [{mimetype:obj} for obj in objs]
    display(*objs, raw=raw, metadata=metadata, include=[mimetype])

def display_pretty(*objs, **kwargs): _display_mimetype('text/plain', objs, **kwargs)
def display_html(*objs, **kwargs): _display_mimetype('text/html', objs, **kwargs)
def display_markdown(*objs, **kwargs): _display_mimetype('text/markdown', objs, **kwargs)
def display_svg(*objs, **kwargs): _display_mimetype('image/svg+xml', objs, **kwargs)
def display_png(*objs, **kwargs): _display_mimetype('image/png', objs, **kwargs)
def display_jpeg(*objs, **kwargs): _display_mimetype('image/jpeg', objs, **kwargs)
def display_webp(*objs, **kwargs): _display_mimetype('image/webp', objs, **kwargs)
def display_latex(*objs, **kwargs): _display_mimetype('text/latex', objs, **kwargs)
def display_json(*objs, **kwargs): _display_mimetype('application/json', objs, **kwargs)
def display_javascript(*objs, **kwargs): _display_mimetype('application/javascript', objs, **kwargs)
def display_pdf(*objs, **kwargs): _display_mimetype('application/pdf', objs, **kwargs)


def update_display(obj, *, display_id, **kwargs):
    """Publish an update to an existing display ID."""
    kwargs['update'] = True
    display(obj, display_id=display_id, **kwargs)


def clear_output(wait=False):
    """Clear captured rich displays, as in IPython's batch publisher."""
    shell = _get_shell()
    (shell.display_pub if shell is not None else DisplayPublisher()).clear_output(wait)


class DisplayPublisher:
    def publish(self, data, metadata=None, *, transient=None, update=False):
        if 'text/plain' in data: print(data['text/plain'])

    def clear_output(self, wait=False):
        print('\033[2K\r', end='')
        sys.stdout.flush()
        print('\033[2K\r', end='')
        sys.stderr.flush()


class DisplayHook:
    """Run the ordinary displayhook without IPython's history cache."""
    def __init__(self, shell):
        self.shell,self.exec_result = shell,None

    @staticmethod
    def semicolon_at_end_of_expression(expression):
        tokens = list(tokenize.generate_tokens(StringIO(expression).readline))
        for typ,text,*_ in reversed(tokens):
            if typ not in (tokenize.ENDMARKER, tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT):
                return typ == tokenize.OP and text == ';'
        return False

    def quiet(self):
        return self.exec_result is not None and self.semicolon_at_end_of_expression(self.exec_result.info.transformed_cell)

    def compute_format_data(self, result): return self.shell.display_formatter.format(result)
    def write_output_prompt(self): print(f'Out[{self.shell.execution_count - 1}]: ', end='')

    def write_format_data(self, data, md):
        if 'text/plain' in data: print(data['text/plain'])

    def __call__(self, result=None):
        if result is None or self.quiet(): return
        self.write_output_prompt()
        data,md = self.compute_format_data(result)
        if self.exec_result is not None: self.exec_result.result = result
        if data: self.write_format_data(data, md)


class RichOutput:
    def __init__(self, data, metadata=None, transient=None, update=False):
        self.data,self.metadata = data,metadata or {}
        self.transient,self.update = transient or {},update
    def _repr_mimebundle_(self, include=None, exclude=None): return self.data,self.metadata


class CapturingDisplayPublisher(DisplayPublisher):
    def __init__(self): self.outputs = []

    def publish(self, data, metadata=None, *, transient=None, update=False):
        self.outputs.append(RichOutput(data, metadata, transient, update))

    def clear_output(self, wait=False):
        super().clear_output(wait)
        self.outputs.clear()


class CapturedIO:
    """The grouped streams and rich outputs of a captured cell."""
    def __init__(self, stdout, stderr, outputs): self._stdout,self._stderr,self.outputs = stdout,stderr,outputs
    @property
    def stdout(self): return self._stdout.getvalue() if self._stdout else ''
    @property
    def stderr(self): return self._stderr.getvalue() if self._stderr else ''
    def __str__(self): return self.stdout

    def show(self):
        sys.stdout.write(self.stdout)
        sys.stderr.write(self.stderr)
        for output in self.outputs: display(output.data, metadata=output.metadata, raw=True)

    __call__ = show


@contextmanager
def capture_output(stdout=True, stderr=True, display=True, *, shell=None):
    """Capture the process streams and the active shell's published displays."""
    if shell is None: shell = _get_shell()
    with ExitStack() as stack:
        if shell is not None: stack.enter_context(shell.builtin_trap())
        out = stack.enter_context(redirect_stdout(StringIO())) if stdout else None
        err = stack.enter_context(redirect_stderr(StringIO())) if stderr else None
        outputs = []
        if display and shell is not None:
            stack.callback(setattr, shell, 'display_pub', shell.display_pub)
            stack.callback(setattr, sys, 'displayhook', sys.displayhook)
            pub = shell.display_pub = CapturingDisplayPublisher()
            outputs = pub.outputs
            def capture_result(result):
                if result is not None:
                    data,md = shell.display_formatter.format(result)
                    if data: pub.publish(data, md)
            sys.displayhook = capture_result
        yield CapturedIO(out, err, outputs)
