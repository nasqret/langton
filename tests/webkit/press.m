// Presses a button of the page with real mouse events in WebKit, the engine of Safari, while the ant runs.
//   clang -fobjc-arc -framework Cocoa -framework WebKit tests/webkit/press.m -o press && ./press http://127.0.0.1:8931/index.html
// The window lies outside the screen and never takes the keyboard. For each place on the button it prints how many of the presses arrived as a click.
#import <Cocoa/Cocoa.h>
#import <WebKit/WebKit.h>

static WKWebView *view;
static NSWindow *window;

static void rest(double seconds) { [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:seconds]]; }

static id ask(NSString *code) {
  __block BOOL done = NO; __block id answer = nil;
  [view evaluateJavaScript:code completionHandler:^(id a, NSError *e) { answer = e ? [NSString stringWithFormat:@"error: %@", e.userInfo[@"WKJavaScriptExceptionMessage"] ?: e] : a; done = YES; }];
  for (int i = 0; i < 1000 && !done; i++) rest(0.005);
  return answer;
}

static void mouse(NSEventType type, NSPoint p) {   // p counts from the upper left corner of the page
  static NSInteger n = 0;
  NSEvent *e = [NSEvent mouseEventWithType:type location:NSMakePoint(p.x, view.bounds.size.height - p.y) modifierFlags:0 timestamp:NSProcessInfo.processInfo.systemUptime
                              windowNumber:window.windowNumber context:nil eventNumber:++n clickCount:type == NSEventTypeMouseMoved ? 0 : 1 pressure:type == NSEventTypeLeftMouseDown];
  if (type == NSEventTypeLeftMouseDown) [view mouseDown:e]; else if (type == NSEventTypeLeftMouseUp) [view mouseUp:e]; else [view mouseMoved:e];
}

int main(int argc, char **argv) {
  @autoreleasepool {
    [NSApplication sharedApplication];
    [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
    NSRect r = NSMakeRect(-4000, -4000, 1200, 1000);
    window = [[NSWindow alloc] initWithContentRect:r styleMask:NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO];
    WKWebViewConfiguration *c = [WKWebViewConfiguration new]; c.websiteDataStore = WKWebsiteDataStore.nonPersistentDataStore;
    view = [[WKWebView alloc] initWithFrame:NSMakeRect(0, 0, r.size.width, r.size.height) configuration:c];
    SEL s = NSSelectorFromString(@"_setWindowOcclusionDetectionEnabled:");   // keep the frames coming although nobody sees the window
    if ([view respondsToSelector:s]) { void (*f)(id, SEL, BOOL) = (void *)[view methodForSelector:s]; f(view, s, NO); }
    window.contentView = view; [window orderBack:nil];
    [view loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:@(argv[1])]]];
    for (int i = 0; i < 100; i++) { rest(0.1); if ([ask(@"document.readyState === 'complete' && !!document.querySelector('#chapters button')") isEqual:@YES]) break; }
    rest(0.5);
    ask(@"window.clicks = 0; window.frames_ = 0; window.b = document.querySelector('#play'); b.scrollIntoView({block: 'center', behavior: 'instant'}); b.addEventListener('click', () => window.clicks++); (function f() { window.frames_++; requestAnimationFrame(f); })(); window.on = () => b.getAttribute('aria-pressed') === 'true'; 0");
    rest(0.3);
    double presses[] = {0.03, 0.09, 0.2}; int lost = 0;
    printf("%s\n%s\n", argv[1], [[ask(@"navigator.userAgent") description] UTF8String]);
    for (NSString *place in @[@"#play span", @"#play svg.x, #play svg", @"edge"]) for (int k = 0; k < 3; k++) {
      int came = 0, all = argc > 2 ? atoi(argv[2]) : 10; double frames = 0;
      for (int i = 0; i < all; i++) {
        ask(@"if (!on()) b.click(); window.clicks = 0; 0"); rest(0.12);
        NSArray *q = ask([place isEqual:@"edge"] ? @"(() => { const r = b.getBoundingClientRect(); return [r.left + 5, r.top + r.height / 2, frames_]; })()"
                          : [NSString stringWithFormat:@"(() => { const r = document.querySelector('%@').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, frames_]; })()", place]);
        if (![q isKindOfClass:NSArray.class]) { printf("no answer: %s\n", [[q description] UTF8String]); return 2; }
        NSPoint p = NSMakePoint([q[0] doubleValue], [q[1] doubleValue]);
        mouse(NSEventTypeMouseMoved, p); mouse(NSEventTypeLeftMouseDown, p); rest(presses[k]); mouse(NSEventTypeLeftMouseUp, p); rest(0.08);
        came += [ask(@"clicks === 1 && !on()") boolValue]; frames += [ask(@"frames_") doubleValue] - [q[2] doubleValue];
      }
      lost += all - came;
      printf("%-24s pressed for %3.0f ms: %2d of %2d arrived (%.0f frames for each press)\n", [place isEqual:@"edge"] ? "edge of the button" : [place hasSuffix:@"span"] ? "word Pause" : "icon", presses[k] * 1000, came, all, frames / all);
    }
    printf(lost ? "LOST %d presses\n" : "every press arrived\n", lost);
    return lost > 0;
  }
}
