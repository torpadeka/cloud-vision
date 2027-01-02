import { configure } from '@testing-library/react';

// The default of one second is too short for a whole page while every core is busy with other tests.
configure({ asyncUtilTimeout: 5000 });

// jsdom knows the dialog element, but can't open or close one.
if (typeof HTMLDialogElement !== 'undefined') {
  HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) {
    this.open = true;
  };
  HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) {
    this.open = false;
    this.dispatchEvent(new Event('close'));
  };
}
